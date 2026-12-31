#!/usr/bin/env python3
"""
novelflow.py — NovelFlow v1.10 一体化长篇小说创作引擎（零第三方依赖）

核心职责：
  1. 大卡给 Agent：unpack / pack 拆解与写回单文件作品大卡（基础设定 + Character 小卡 + 伏笔账本）
  2. 树图给导演：plan-init / tree 生成纯净 Mermaid 剧情分叉树（主干折叠+因果连线+本章展开）与可折叠本地规划单
  3. 精准装配与局部重拍：assemble 合并公开透明基座 + 大卡设定 + 登场 Character + 节点小卡 + 摄影指导历史
  4. 审稿脱壳与自动扫雷：strip 一键剥离审稿标注；audit 动态读取基座与大卡禁词并扫描异常
  5. 写后状态闭环：record 记录实际落笔摘要、视角手法与伏笔流转，同步刷新全书总树与大卡槽位
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

# Ensure UTF-8 I/O on Windows PowerShell and pipes
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
BASE_FILE = ROOT / "base" / "FOUNDATION.md"
WORKS_DIR = ROOT / "works"
STYLES_DIR = ROOT / "styles"
FRAMEWORKS_DIR = ROOT / "frameworks"
RUNTIME_WORKS_DIR = ROOT / ".runtime" / "works"

SLOT_ORDER = ["META", "WORLD", "CHARACTERS", "TIMELINE", "THREADS", "ANCHORS", "ROADMAP"]
DEFAULT_ASSEMBLE_SLOTS = ["META", "WORLD", "TIMELINE", "THREADS", "ANCHORS"]

SLOT_TAG_RE = re.compile(r"^\s*<!--\s*@SLOT:([A-Z0-9_]+)\s*-->\s*$", re.MULTILINE)
CHAR_HEADER_RE = re.compile(r"^###\s+(.+)$", re.MULTILINE)
THREAD_LINE_RE = re.compile(r"^\s*-\s*\[([ xX])\]\s*(.+)$", re.MULTILINE)
DETAILS_RE = re.compile(r"<details>\s*<summary>(.*?)</summary>(.*?)</details>", re.DOTALL)
AUDIT_BANNED_BLOCK_RE = re.compile(
    r"<!--\s*@AUDIT_BANNED:START\s*-->(.*?)<!--\s*@AUDIT_BANNED:END\s*-->",
    re.DOTALL,
)

LEGACY_HEADING_MAP = [
    (re.compile(r"^##\s*一、"), "TIMELINE"),
    (re.compile(r"^##\s*二、"), "WORLD"),
    (re.compile(r"^##\s*三、"), "CHARACTERS"),
    (re.compile(r"^##\s*四、"), "ANCHORS"),
    (re.compile(r"^##\s*五、"), "ROADMAP"),
]


def safe_slug(text: str) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff-]+", "_", text.strip()).strip("_") or "item"


def mermaid_label(text: str) -> str:
    cleaned = text.replace('"', "'").replace("\n", " ").strip()
    return cleaned


def split_csv(raw: str) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"[,，、;；]+", raw)
    out = []
    for p in parts:
        val = p.strip()
        if val and val not in ("无", "空", "-", "none", "None") and not val.startswith("（"):
            out.append(val)
    return out


def parse_master_card(text: str) -> dict[str, str]:
    matches = list(SLOT_TAG_RE.finditer(text))
    slots: dict[str, str] = {}
    if matches:
        preamble = text[: matches[0].start()].strip()
        if preamble:
            slots["HEADER"] = preamble
        for idx, m in enumerate(matches):
            name = m.group(1).upper()
            start = m.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
            slots[name] = text[start:end].strip()
        return slots

    lines = text.splitlines()
    current = "META"
    buffers: dict[str, list[str]] = {current: []}
    for line in lines:
        for pat, target in LEGACY_HEADING_MAP:
            if pat.match(line):
                current = target
                buffers.setdefault(current, [])
                break
        buffers[current].append(line)
    return {k: "\n".join(v).strip() for k, v in buffers.items() if "\n".join(v).strip()}


def extract_character_cards(characters_md: str) -> list[dict[str, str]]:
    matches = list(CHAR_HEADER_RE.finditer(characters_md))
    cards: list[dict[str, str]] = []
    for idx, m in enumerate(matches):
        title = m.group(1).strip()
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(characters_md)
        cards.append({"id": safe_slug(title), "title": title, "content": characters_md[start:end].strip()})
    return cards


def parse_threads_md(threads_md: str) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for m in THREAD_LINE_RE.finditer(threads_md or ""):
        done = m.group(1).lower() == "x"
        raw = m.group(2).strip()
        if "：" in raw:
            name, note = raw.split("：", 1)
        elif ":" in raw:
            name, note = raw.split(":", 1)
        else:
            name, note = raw, ""
        name = name.strip()
        if name and not name.startswith("示例"):
            items.append(
                {
                    "name": name,
                    "note": note.strip(),
                    "status": "resolved" if done else "active",
                    "origin": "大卡初始",
                }
            )
    return items


def load_state(work_dir: Path, work_id: str) -> dict:
    sf = work_dir / "state.json"
    if sf.exists():
        return json.loads(sf.read_text(encoding="utf-8"))
    return {"work_id": work_id, "chapters": [], "threads": []}


def save_state(work_dir: Path, state: dict) -> None:
    (work_dir / "state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def find_card_file(directory: Path, query: str) -> Path | None:
    if not directory.exists():
        return None
    direct = directory / f"{query}.md"
    if direct.exists():
        return direct
    q_low = query.lower()
    for p in sorted(directory.glob("*.md")):
        if p.name == "_TEMPLATE.md":
            continue
        if q_low == p.stem.lower() or q_low in p.stem.lower():
            return p
        first_line = p.read_text(encoding="utf-8").splitlines()[0] if p.stat().st_size else ""
        if q_low in first_line.lower():
            return p
    return None


def parse_plan_file(plan_path: Path) -> dict:
    text = plan_path.read_text(encoding="utf-8")
    chapter_m = re.search(r"^#\s*章节规划\s*[·|｜-]\s*(.+)$", text, re.MULTILINE)
    chapter = chapter_m.group(1).strip() if chapter_m else plan_path.stem
    beats: list[dict] = []

    for m in DETAILS_RE.finditer(text):
        summary_raw = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        body = m.group(2)
        id_m = re.match(r"([A-Za-z0-9_-]+)\s*[·|｜:：-]\s*(.+)", summary_raw)
        if id_m:
            beat_id = id_m.group(1).strip()
            beat_title = re.sub(r"（[^）]*展开[^）]*）", "", id_m.group(2)).strip()
        else:
            beat_id = f"B{len(beats) + 1}"
            beat_title = summary_raw

        def get_field(prefix_pattern: str) -> str:
            fm = re.search(rf"^\s*-\s*\*\*{prefix_pattern}\*\*\s*[：:]\s*(.*)$", body, re.MULTILINE)
            return fm.group(1).strip() if fm else ""

        beats.append(
            {
                "id": beat_id,
                "title": beat_title,
                "plot": get_field(r"Plot(?:\s*情节)?"),
                "upstream": split_csv(get_field(r"Upstream(?:\s*承接伏笔/前因)?")),
                "spawns": split_csv(get_field(r"Spawns(?:\s*触发伏笔/后果)?")),
                "characters": split_csv(get_field(r"Character(?:s)?")),
                "styles": split_csv(get_field(r"Style(?:s)?")),
                "frameworks": split_csv(get_field(r"Framework(?:s)?")),
                "direction": get_field(r"Direction(?:\s*拍法备注)?"),
            }
        )
    return {"chapter": chapter, "beats": beats}


def render_scoped_mermaid(state: dict, chapter: str | None = None, beats: list[dict] | None = None) -> str:
    lines = ["flowchart TD"]
    chapters = state.get("chapters", [])
    threads = state.get("threads", [])

    # 1. Collapsed trunk of past chapters
    prev_trunk_id = None
    if chapters:
        if len(chapters) > 2:
            early = chapters[:-1]
            label = f"已完结主干折叠：{early[0]['chapter']} ~ {early[-1]['chapter']}（共 {len(early)} 章）"
            lines.append(f'    TRUNK["{mermaid_label(label)}"]')
            last_ch = chapters[-1]
            lines.append(f'    PREV["上一章 · {mermaid_label(last_ch["chapter"])}：{mermaid_label(last_ch["summary"][:28])}"]')
            lines.append("    TRUNK --> PREV")
            prev_trunk_id = "PREV"
        else:
            for idx, ch in enumerate(chapters):
                nid = f"CH{idx + 1}"
                lines.append(f'    {nid}["{mermaid_label(ch["chapter"])}：{mermaid_label(ch["summary"][:28])}"]')
                if prev_trunk_id:
                    lines.append(f"    {prev_trunk_id} --> {nid}")
                prev_trunk_id = nid
    else:
        lines.append('    START["作品起点（大卡基础设定已挂载）"]')
        prev_trunk_id = "START"

    # 2. Only pull upstream threads relevant to current beats (or all active threads if no beats)
    active_threads = [t for t in threads if t.get("status") == "active"]
    referenced_upstream = set()
    if beats:
        for b in beats:
            referenced_upstream.update(b.get("upstream", []))

    shown_threads: dict[str, str] = {}
    for idx, t in enumerate(active_threads):
        name = t["name"]
        if not referenced_upstream or any(name in r or r in name for r in referenced_upstream):
            tid = f"T{idx + 1}"
            shown_threads[name] = tid
            origin = t.get("origin", "前文")
            lines.append(f'    {tid}(("旧伏笔 · {mermaid_label(name)}｜源自：{mermaid_label(origin)}"))')

    # 3. Expand current chapter beats (pure plot & causality only!)
    if beats:
        ch_title = chapter or "本章"
        lines.append(f'    subgraph CUR["本章展开 · {mermaid_label(ch_title)}"]')
        prev_beat_id = None
        for b in beats:
            bid = safe_slug(b["id"])
            plot_txt = b["plot"] if b["plot"] and not b["plot"].startswith("（") else b["title"]
            lines.append(f'        {bid}["{mermaid_label(b["id"])} · {mermaid_label(plot_txt[:36])}"]')
            if prev_beat_id:
                lines.append(f"        {prev_beat_id} --> {bid}")
            prev_beat_id = bid
        lines.append("    end")

        first_bid = safe_slug(beats[0]["id"])
        if prev_trunk_id:
            lines.append(f"    {prev_trunk_id} --> {first_bid}")

        # Connect upstream threads & newly spawned threads
        spawn_idx = 0
        for b in beats:
            bid = safe_slug(b["id"])
            for up in b.get("upstream", []):
                matched_tid = None
                for tname, tid in shown_threads.items():
                    if tname in up or up in tname:
                        matched_tid = tid
                        break
                if not matched_tid:
                    matched_tid = f"UP_{safe_slug(up)}"
                    shown_threads[up] = matched_tid
                    lines.append(f'    {matched_tid}(("前因/伏笔 · {mermaid_label(up)}"))')
                lines.append(f"    {matched_tid} -.因果牵动.-> {bid}")
            for sp in b.get("spawns", []):
                spawn_idx += 1
                sid = f"SP{spawn_idx}"
                lines.append(f'    {sid}(("新分支/伏笔 · {mermaid_label(sp)}"))')
                lines.append(f"    {bid} -.埋入/分叉.-> {sid}")
    else:
        for tname, tid in shown_threads.items():
            if prev_trunk_id:
                lines.append(f"    {prev_trunk_id} -.活跃伏笔.-> {tid}")

    return "\n".join(lines)


def write_master_tree_file(work_dir: Path, state: dict) -> Path:
    chapters = state.get("chapters", [])
    threads = state.get("threads", [])
    work_id = state.get("work_id", work_dir.name)

    m_lines = ["flowchart TD", f'    ROOT["《{mermaid_label(work_id)}》起点"]']
    prev_id = "ROOT"
    for idx, ch in enumerate(chapters):
        cid = f"C{idx + 1}"
        m_lines.append(f'    {cid}["{mermaid_label(ch["chapter"])}：{mermaid_label(ch["summary"][:36])}"]')
        m_lines.append(f"    {prev_id} --> {cid}")
        for b_idx, b in enumerate(ch.get("beats", [])):
            bid = f"{cid}_B{b_idx + 1}"
            m_lines.append(f'    {bid}["{mermaid_label(b.get("id", f"B{b_idx+1}"))} · {mermaid_label(b.get("title", "")[:28])}"]')
            m_lines.append(f"    {cid} --> {bid}")
        prev_id = cid

    for idx, t in enumerate(threads):
        tid = f"TH{idx + 1}"
        status_tag = "活跃" if t.get("status") == "active" else "已收"
        m_lines.append(f'    {tid}(("{status_tag}伏笔 · {mermaid_label(t["name"])}"))')
        origin_ch = t.get("origin", "")
        linked = False
        for c_idx, ch in enumerate(chapters):
            if origin_ch and origin_ch == ch["chapter"]:
                m_lines.append(f"    C{c_idx + 1} -.埋线.-> {tid}")
                linked = True
                break
        if not linked:
            m_lines.append(f"    ROOT -.初始伏笔.-> {tid}")

    doc: list[str] = [
        f"# 《{work_id}》全书完整剧情树与状态总账",
        "",
        "> **Base 基座**：`base/FOUNDATION.md`（公开透明常驻，不塞入树节点）",
        f"> **最后同步**：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## 一、全书完整剧情分叉树（纯净情节与伏笔视图）",
        "",
        "```mermaid",
        *m_lines,
        "```",
        "",
        "## 二、活跃与已收伏笔账本（Threads）",
        "",
    ]
    if threads:
        for t in threads:
            mark = "x" if t.get("status") == "resolved" else " "
            note = f"：{t['note']}" if t.get("note") else ""
            origin = f"（源自：{t.get('origin', '大卡')}）"
            doc.append(f"- [{mark}] **{t['name']}**{note} {origin}")
    else:
        doc.append("- 暂无记录伏笔。")

    doc += [
        "",
        "## 三、摄影指导视角与技法历史（防长篇变流水账）",
        "",
        "| 章节 | 视角 | Style | Framework | 核心摘要 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    if chapters:
        for ch in chapters:
            st = "、".join(ch.get("styles", [])) or "-"
            fw = "、".join(ch.get("frameworks", [])) or "-"
            doc.append(f"| {ch['chapter']} | {ch.get('perspective', '-')} | {st} | {fw} | {ch['summary']} |")
    else:
        doc.append("| - | - | - | - | 尚未记录完稿章节 |")

    out_path = work_dir / "全书完整总树.md"
    out_path.write_text("\n".join(doc) + "\n", encoding="utf-8")
    return out_path


# -------------------- Subcommands --------------------

def cmd_unpack(args: argparse.Namespace) -> int:
    card_path = Path(args.card).resolve()
    if not card_path.exists():
        print(f"[ERROR] 找不到作品大卡文件: {card_path}", file=sys.stderr)
        return 1

    work_id = args.work or card_path.stem.replace("_作品大卡", "")
    text = card_path.read_text(encoding="utf-8")
    slots = parse_master_card(text)

    work_dir = RUNTIME_WORKS_DIR / work_id
    char_dir = work_dir / "characters"
    (work_dir / "plans").mkdir(parents=True, exist_ok=True)
    char_dir.mkdir(parents=True, exist_ok=True)

    # Clear stale character cards before re-extracting
    for old in char_dir.glob("*.md"):
        old.unlink()

    manifest = {"work_id": work_id, "source": str(card_path), "slots": [], "characters": []}
    for slot_name, body in slots.items():
        slot_file = work_dir / f"{slot_name.lower()}.md"
        slot_file.write_text(body + "\n", encoding="utf-8")
        if slot_name != "HEADER":
            manifest["slots"].append({"name": slot_name, "chars": len(body)})

    if "CHARACTERS" in slots:
        for c in extract_character_cards(slots["CHARACTERS"]):
            cfile = char_dir / f"{c['id']}.md"
            cfile.write_text(c["content"] + "\n", encoding="utf-8")
            manifest["characters"].append({"id": c["id"], "title": c["title"]})

    # Merge initial threads from THREADS slot into state.json without losing recorded history
    state = load_state(work_dir, work_id)
    existing_names = {t["name"] for t in state.get("threads", [])}
    for t in parse_threads_md(slots.get("THREADS", "")):
        if t["name"] not in existing_names:
            state.setdefault("threads", []).append(t)
    save_state(work_dir, state)
    master_tree = write_master_tree_file(work_dir, state)

    (work_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[OK] 已拆卡入槽: {work_id} -> {work_dir}")
    print(f"     基础设定槽 ({len(manifest['slots'])}): {', '.join(s['name'] for s in manifest['slots'])}")
    print(f"     Character 小卡 ({len(manifest['characters'])}): {', '.join(c['title'] for c in manifest['characters'])}")
    print(f"     全书完整总树已刷新: {master_tree}")
    return 0


def cmd_plan_init(args: argparse.Namespace) -> int:
    work_dir = RUNTIME_WORKS_DIR / args.work
    if not work_dir.exists():
        print(f"[ERROR] 未找到已拆槽的作品: {args.work}（请先运行 unpack）", file=sys.stderr)
        return 1

    state = load_state(work_dir, args.work)
    char_names = [p.stem for p in sorted((work_dir / "characters").glob("*.md"))]
    default_char = "、".join(char_names[:2]) if char_names else "主角名"

    beats = [
        {"id": "B1", "title": "切入情节", "plot": "（填写 B1 情节与触发事件）", "upstream": [], "spawns": []},
        {"id": "B2", "title": "冲突或转折推进", "plot": "（填写 B2 冲突或因果转折）", "upstream": [], "spawns": []},
        {"id": "B3", "title": "收束与下步钩子", "plot": "（填写 B3 落地结果与新钩子）", "upstream": [], "spawns": []},
    ]
    mermaid = render_scoped_mermaid(state, chapter=args.chapter, beats=beats)

    lines = [
        f"# 章节规划 · {args.chapter}",
        "",
        f"> **作品**：`{args.work}` ｜ **Base 底层基座**：`base/FOUNDATION.md`（常驻生效，不塞入树节点）",
        "> **使用方式**：上方只看纯净剧情因果树；下方点开任意情节节点即可直接查看或修改 `Character` / `Style` / `Framework` 与拍法，保存后 Agent 读取本文件立刻生效。",
        "",
        "## 一、写前纯净剧情分叉树（主干折叠 + 因果连线 + 本章展开）",
        "",
        "```mermaid",
        mermaid,
        "```",
        "",
        "## 二、情节节点可折叠配置（点开展开 / 直接编辑）",
        "",
    ]

    for b in beats:
        lines += [
            "<details>",
            f"<summary><b>{b['id']} · {b['title']}（点开展开 / 修改拍法）</b></summary>",
            "",
            f"- **Plot 情节**：{b['plot']}",
            "- **Upstream 承接伏笔/前因**：无",
            "- **Spawns 触发伏笔/后果**：无",
            f"- **Character**：{default_char}",
            "- **Style**：无",
            "- **Framework**：无",
            "- **Direction 拍法备注**：（填写视角、镜头距离、节奏或导演批注）",
            "",
            "</details>",
            "",
        ]

    out_path = Path(args.out).resolve() if args.out else (work_dir / "plans" / f"{safe_slug(args.chapter)}.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] 已生成可折叠章节规划单: {out_path}")
    return 0


def cmd_tree(args: argparse.Namespace) -> int:
    work_dir = RUNTIME_WORKS_DIR / args.work
    if not work_dir.exists():
        print(f"[ERROR] 未找到已拆槽的作品: {args.work}", file=sys.stderr)
        return 1

    state = load_state(work_dir, args.work)
    master_path = write_master_tree_file(work_dir, state)

    beats = None
    chapter = args.chapter
    if args.plan:
        parsed = parse_plan_file(Path(args.plan).resolve())
        beats = parsed["beats"]
        chapter = chapter or parsed["chapter"]

    scoped = render_scoped_mermaid(state, chapter=chapter, beats=beats)
    output = "\n".join(
        [
            f"<!-- Base: base/FOUNDATION.md | Work: {args.work} -->",
            "```mermaid",
            scoped,
            "```",
            f"\n[全书完整总树已同步]: {master_path}",
        ]
    )
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(output + "\n", encoding="utf-8")
        print(f"[OK] 已输出联动剧情树: {out_p}")
    else:
        print(output)
    return 0


def cmd_assemble(args: argparse.Namespace) -> int:
    sections: list[str] = ["# NovelFlow v1.10 · Agent 精准写作装配包"]

    # 1. Transparent Base Foundation
    if not args.no_base and BASE_FILE.exists():
        sections.append("## [Base · 公开透明底层基座]\n\n" + BASE_FILE.read_text(encoding="utf-8").strip())

    work_dir = RUNTIME_WORKS_DIR / args.work if args.work else None
    if work_dir and not work_dir.exists():
        candidates = list(WORKS_DIR.glob(f"*{args.work}*.md"))
        if candidates:
            cmd_unpack(argparse.Namespace(card=str(candidates[0]), work=args.work))
        else:
            print(f"[ERROR] 未找到作品 {args.work}，请先运行 unpack 或检查 works/", file=sys.stderr)
            return 1

    # Gather characters / styles / frameworks from plan if provided
    req_chars = split_csv(args.characters)
    req_styles = split_csv(args.styles)
    req_frameworks = split_csv(args.frameworks)
    selected_beats: list[dict] = []

    if args.plan:
        plan_path = Path(args.plan).resolve()
        if not plan_path.exists():
            print(f"[ERROR] 找不到规划单: {plan_path}", file=sys.stderr)
            return 1
        parsed = parse_plan_file(plan_path)
        beats = parsed["beats"]
        if args.node:
            beats = [b for b in beats if b["id"].lower() == args.node.strip().lower()]
            if not beats:
                print(f"[ERROR] 规划单中未找到节点: {args.node}", file=sys.stderr)
                return 1
        selected_beats = beats
        for b in beats:
            for c in b["characters"]:
                if c not in req_chars:
                    req_chars.append(c)
            for s in b["styles"]:
                if s not in req_styles:
                    req_styles.append(s)
            for f in b["frameworks"]:
                if f not in req_frameworks:
                    req_frameworks.append(f)

    # 2. Work foundational slots + Character cards (deduplicated!)
    if work_dir:
        req_slots = [s.strip().upper() for s in args.slots.split(",") if s.strip()] if args.slots else list(DEFAULT_ASSEMBLE_SLOTS)
        if req_chars and "CHARACTERS" in req_slots:
            req_slots = [s for s in req_slots if s != "CHARACTERS"]

        for slot in req_slots:
            sf = work_dir / f"{slot.lower()}.md"
            if sf.exists():
                sections.append(f"## [Work 大卡设定 · {args.work} / {slot}]\n\n" + sf.read_text(encoding="utf-8").strip())

        char_dir = work_dir / "characters"
        loaded_chars: set[Path] = set()
        for rc in req_chars:
            matched = [p for p in sorted(char_dir.glob("*.md")) if rc in p.stem]
            for mp in matched:
                if mp not in loaded_chars:
                    loaded_chars.add(mp)
                    sections.append(f"## [Character · {mp.stem}]\n\n" + mp.read_text(encoding="utf-8").strip())

        # Cinematographer recent history
        state = load_state(work_dir, args.work)
        recent = state.get("chapters", [])[-5:]
        if recent:
            hist_lines = ["## [Cinematographer · 近期视角与手法历史（防单一流水账）]", ""]
            for ch in recent:
                st = "、".join(ch.get("styles", [])) or "默认"
                fw = "、".join(ch.get("frameworks", [])) or "无"
                hist_lines.append(f"- **{ch['chapter']}**｜视角：{ch.get('perspective', '-')}｜Style：{st}｜Framework：{fw}｜{ch['summary']}")
            sections.append("\n".join(hist_lines))

    # 3. Selected chapter/node plan directive
    if selected_beats:
        beat_lines = ["## [Target Beats · 本次目标情节节点]", ""]
        for b in selected_beats:
            beat_lines.append(f"### {b['id']} · {b['title']}")
            if b["plot"]:
                beat_lines.append(f"- **Plot**：{b['plot']}")
            if b["upstream"]:
                beat_lines.append(f"- **Upstream 承接**：{'、'.join(b['upstream'])}")
            if b["spawns"]:
                beat_lines.append(f"- **Spawns 触发**：{'、'.join(b['spawns'])}")
            if b["characters"]:
                beat_lines.append(f"- **Character**：{'、'.join(b['characters'])}")
            if b["styles"]:
                beat_lines.append(f"- **Style**：{'、'.join(b['styles'])}")
            if b["frameworks"]:
                beat_lines.append(f"- **Framework**：{'、'.join(b['frameworks'])}")
            if b["direction"]:
                beat_lines.append(f"- **Direction 拍法备注**：{b['direction']}")
            beat_lines.append("")
        sections.append("\n".join(beat_lines).strip())

    # 4. Pluggable Style & Framework cards
    for st in req_styles:
        cf = find_card_file(STYLES_DIR, st)
        if cf:
            sections.append(f"## [Style · {cf.stem}]\n\n" + cf.read_text(encoding="utf-8").strip())
        else:
            print(f"[WARN] 未找到 Style 小卡: {st}（可忽略或新建 styles/{st}.md）", file=sys.stderr)

    for fw in req_frameworks:
        cf = find_card_file(FRAMEWORKS_DIR, fw)
        if cf:
            sections.append(f"## [Framework · {cf.stem}]\n\n" + cf.read_text(encoding="utf-8").strip())
        else:
            print(f"[WARN] 未找到 Framework 小卡: {fw}（可忽略或新建 frameworks/{fw}.md）", file=sys.stderr)

    output = "\n\n---\n\n".join(sections) + "\n"
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(output, encoding="utf-8")
        print(f"[OK] 已输出装配包: {out_p} ({len(output)} 字符)")
    else:
        print(output)
    return 0


def cmd_strip(args: argparse.Namespace) -> int:
    src = Path(args.draft).resolve()
    if not src.exists():
        print(f"[ERROR] 找不到审稿稿文件: {src}", file=sys.stderr)
        return 1
    lines = src.read_text(encoding="utf-8").splitlines()
    cleaned: list[str] = []
    for ln in lines:
        s = ln.strip()
        if re.match(r"^<!--\s*@BEAT:.*-->$", s):
            continue
        if re.match(r"^>\s*[\[【]审稿标", s):
            continue
        if re.match(r"^>\s*\*\*[\[【]审稿标", s):
            continue
        cleaned.append(ln)
    result = re.sub(r"\n{3,}", "\n\n", "\n".join(cleaned)).strip() + "\n"
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(result, encoding="utf-8")
        print(f"[OK] 已脱壳输出纯净定稿: {out_p} ({len(re.sub(r'\s+', '', result))} 非空字符)")
    else:
        print(result)
    return 0


def load_banned_words(work_id: str | None) -> list[str]:
    words: list[str] = []
    if BASE_FILE.exists():
        m = AUDIT_BANNED_BLOCK_RE.search(BASE_FILE.read_text(encoding="utf-8"))
        if m:
            for ln in m.group(1).splitlines():
                w = ln.strip().lstrip("-*").strip()
                if w:
                    words.append(w)
    if work_id:
        anchors = RUNTIME_WORKS_DIR / work_id / "anchors.md"
        if anchors.exists():
            for ln in anchors.read_text(encoding="utf-8").splitlines():
                if "禁止出现" in ln:
                    raw = re.split(r"[：:]", ln, maxsplit=1)[-1]
                    words.extend(split_csv(raw))
    return list(dict.fromkeys(words))


def cmd_audit(args: argparse.Namespace) -> int:
    src = Path(args.draft).resolve()
    if not src.exists():
        print(f"[ERROR] 找不到待检正文: {src}", file=sys.stderr)
        return 1

    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()
    no_ws = len(re.sub(r"\s+", "", text))
    hanzi = len(re.findall(r"[\u4e00-\u9fff]", text))
    banned = load_banned_words(args.work)

    issues: list[str] = []
    for idx, ln in enumerate(lines, start=1):
        for w in banned:
            if w in ln:
                issues.append(f"L{idx}: 命中禁词 `{w}`")
        if re.search(r"@BEAT:|[\[【]审稿标", ln):
            issues.append(f"L{idx}: 残留审稿标注（定稿前请先运行 strip 脱壳）")
        if not ln.lstrip().startswith("#") and re.search(r"第[一二三四五六七八九十百千0-9]+[章幕节]", ln):
            issues.append(f"L{idx}: 正文疑似出现元叙事章回编号 -> {ln.strip()[:30]}")

    simile_hits = re.findall(r"(?:像[^，。！？\n]{1,16}(?:一样|似的|般)|仿佛)", text)

    print(f"== NovelFlow v1.10 出稿扫雷报告: {src.name} ==")
    print(f"字数统计: {no_ws} 非空字符（纯汉字 {hanzi} 字）")
    print(f"比喻密度（像…一样/仿佛）: {len(simile_hits)} 处")
    if issues:
        print(f"[WARN] 发现 {len(issues)} 处问题:")
        for item in issues:
            print(f"  - {item}")
        return 2
    print("[PASS] 禁词、元叙事编号与审稿标残留检查全部通过。")
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    work_dir = RUNTIME_WORKS_DIR / args.work
    if not work_dir.exists():
        print(f"[ERROR] 未找到已拆槽的作品: {args.work}", file=sys.stderr)
        return 1

    state = load_state(work_dir, args.work)
    beats = []
    if args.plan:
        parsed = parse_plan_file(Path(args.plan).resolve())
        beats = [{"id": b["id"], "title": b["title"]} for b in parsed["beats"]]

    entry = {
        "chapter": args.chapter,
        "summary": args.summary.strip(),
        "perspective": args.perspective.strip() or "默认视角",
        "styles": split_csv(args.styles),
        "frameworks": split_csv(args.frameworks),
        "beats": beats,
        "recorded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

    # Replace if same chapter already recorded, else append
    chapters = state.setdefault("chapters", [])
    replaced = False
    for idx, ch in enumerate(chapters):
        if ch["chapter"] == args.chapter:
            chapters[idx] = entry
            replaced = True
            break
    if not replaced:
        chapters.append(entry)

    # Update threads ledger
    threads = state.setdefault("threads", [])
    for new_t in split_csv(args.add_thread):
        if not any(t["name"] == new_t for t in threads):
            threads.append({"name": new_t, "note": "", "status": "active", "origin": args.chapter})
    for res_t in split_csv(args.resolve_thread):
        for t in threads:
            if res_t in t["name"] or t["name"] in res_t:
                t["status"] = "resolved"

    save_state(work_dir, state)

    # Sync THREADS & TIMELINE slots so `pack` writes updated state back to Master Work Card
    thread_lines = ["## 活跃伏笔与支线账本（`- [ ]` 活跃中 / `- [x]` 已回收）"]
    for t in threads:
        mark = "x" if t.get("status") == "resolved" else " "
        note = f"：{t['note']}" if t.get("note") else ""
        thread_lines.append(f"- [{mark}] {t['name']}{note}")
    (work_dir / "threads.md").write_text("\n".join(thread_lines) + "\n", encoding="utf-8")

    timeline_lines = [
        "## 连贯剧情脉络与当前进度",
        f"- **当前最新进度**：{args.chapter} 已完成",
        "- **已发生脉络**：",
    ]
    for ch in chapters:
        timeline_lines.append(f"  - **{ch['chapter']}**：{ch['summary']}")
    (work_dir / "timeline.md").write_text("\n".join(timeline_lines) + "\n", encoding="utf-8")

    master_tree = write_master_tree_file(work_dir, state)
    print(f"[OK] 已记录写后状态: {args.work} / {args.chapter}")
    print(f"     已同步 timeline.md、threads.md 与 {master_tree}")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    work_dir = RUNTIME_WORKS_DIR / args.work
    if not work_dir.exists():
        print(f"[ERROR] 未找到已拆槽的作品: {work_dir}", file=sys.stderr)
        return 1

    parts: list[str] = []
    header_file = work_dir / "header.md"
    if header_file.exists():
        parts.append(header_file.read_text(encoding="utf-8").strip())

    # Only pack standard slots plus any custom slots declared in manifest.json
    allowed_slots = set(SLOT_ORDER)
    manifest_file = work_dir / "manifest.json"
    if manifest_file.exists():
        manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
        for item in manifest_data.get("slots", []):
            allowed_slots.add(str(item.get("name", "")).upper())

    existing = {
        p.stem.upper(): p
        for p in work_dir.glob("*.md")
        if p.stem.upper() in allowed_slots
    }
    ordered = [s for s in SLOT_ORDER if s in existing] + [s for s in sorted(existing) if s not in SLOT_ORDER]

    for name in ordered:
        body = existing[name].read_text(encoding="utf-8").strip()
        parts.append(f"<!-- @SLOT:{name} -->\n\n{body}")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n\n---\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"[OK] 已反向写回单文件作品大卡: {out_path} ({len(ordered)} 个槽位)")
    return 0


def cmd_list(_args: argparse.Namespace) -> int:
    print("== Base: 公开透明底层基座 ==")
    print(f"  - {BASE_FILE.relative_to(ROOT)} ({'存在' if BASE_FILE.exists() else '缺失'})")

    def show_dir(label: str, d: Path) -> None:
        print(f"\n== {label} ==")
        items = [p for p in sorted(d.glob("*.md")) if p.name != "_TEMPLATE.md"] if d.exists() else []
        if not items:
            print("  (当前为空，可按 _TEMPLATE.md 按需插卡)")
        for p in items:
            h1 = next((ln[2:].strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("# ")), p.stem)
            print(f"  - {p.stem} ｜ {h1}")

    show_dir("Style · 可插拔视角/节奏小卡 (styles/)", STYLES_DIR)
    show_dir("Framework · 可插拔结构/氛围小卡 (frameworks/)", FRAMEWORKS_DIR)
    show_dir("Work · 单文件作品大卡 (works/)", WORKS_DIR)

    if RUNTIME_WORKS_DIR.exists():
        print("\n== 已挂载运行作品 (.runtime/works/) ==")
        dirs = [d for d in sorted(RUNTIME_WORKS_DIR.iterdir()) if d.is_dir()]
        if not dirs:
            print("  (暂无)")
        for d in dirs:
            print(f"  - {d.name}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NovelFlow v1.10 长篇小说创作与剧情树引擎")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ls = sub.add_parser("list", help="列出公开基座、小卡与已挂载作品")
    p_ls.set_defaults(func=cmd_list)

    p_unp = sub.add_parser("unpack", help="拆解单文件作品大卡并挂载 Character 小卡与伏笔账本")
    p_unp.add_argument("card", help="单文件作品大卡 .md 路径")
    p_unp.add_argument("--work", help="可选：作品 ID（默认取文件名）")
    p_unp.set_defaults(func=cmd_unpack)

    p_pi = sub.add_parser("plan-init", help="生成本章写前纯净剧情树与可折叠节点规划单")
    p_pi.add_argument("--work", required=True, help="作品 ID")
    p_pi.add_argument("--chapter", required=True, help="章节名称（如 第1章）")
    p_pi.add_argument("--out", help="可选：规划单输出路径")
    p_pi.set_defaults(func=cmd_plan_init)

    p_tr = sub.add_parser("tree", help="生成本章联动剧情树（主干折叠+因果连线+本章展开）并刷新全书总树")
    p_tr.add_argument("--work", required=True, help="作品 ID")
    p_tr.add_argument("--chapter", help="可选：章节名称")
    p_tr.add_argument("--plan", help="可选：读取可折叠章节规划单展开本章节点")
    p_tr.add_argument("--out", help="可选：写入指定文件")
    p_tr.set_defaults(func=cmd_tree)

    p_asm = sub.add_parser("assemble", help="将公开基座 + 大卡基础设定 + 登场 Character + 节点小卡拼装给 Agent")
    p_asm.add_argument("--work", help="作品 ID")
    p_asm.add_argument("--plan", help="可选：章节规划单路径（自动提取各节 Character/Style/Framework）")
    p_asm.add_argument("--node", help="可选：仅装配单个情节节点（用于局部重拍，如 B2）")
    p_asm.add_argument("--slots", default="", help="可选：指定大卡槽位，逗号分隔")
    p_asm.add_argument("--characters", default="", help="可选：额外指定登场 Character")
    p_asm.add_argument("--styles", default="", help="可选：额外指定 Style 小卡")
    p_asm.add_argument("--frameworks", default="", help="可选：额外指定 Framework 小卡")
    p_asm.add_argument("--no-base", action="store_true", help="不加载 base/FOUNDATION.md")
    p_asm.add_argument("--out", help="可选：输出到指定文件")
    p_asm.set_defaults(func=cmd_assemble)

    p_st = sub.add_parser("strip", help="将带审稿标注的草稿一键脱壳为纯净定稿正文")
    p_st.add_argument("draft", help="审稿稿文件路径")
    p_st.add_argument("--out", help="可选：纯净定稿输出路径")
    p_st.set_defaults(func=cmd_strip)

    p_au = sub.add_parser("audit", help="按基座与大卡禁词自动扫雷检查正文")
    p_au.add_argument("draft", help="待检查正文路径")
    p_au.add_argument("--work", help="可选：作品 ID（同时加载本书私有禁词表）")
    p_au.set_defaults(func=cmd_audit)

    p_rec = sub.add_parser("record", help="写后记录本章实际摘要、视角手法与伏笔流转，并同步全书总树")
    p_rec.add_argument("--work", required=True, help="作品 ID")
    p_rec.add_argument("--chapter", required=True, help="章节名称")
    p_rec.add_argument("--summary", required=True, help="本章实际发生摘要")
    p_rec.add_argument("--perspective", default="", help="本章主要视角（如 第一人称 / 第三人称）")
    p_rec.add_argument("--styles", default="", help="本章使用的 Style 小卡")
    p_rec.add_argument("--frameworks", default="", help="本章使用的 Framework 小卡")
    p_rec.add_argument("--add-thread", default="", help="新埋伏笔（逗号分隔）")
    p_rec.add_argument("--resolve-thread", default="", help="已收伏笔（逗号分隔）")
    p_rec.add_argument("--plan", help="可选：关联规划单同步节点列表")
    p_rec.set_defaults(func=cmd_record)

    p_pk = sub.add_parser("pack", help="将更新后的运行槽位反向写回单文件作品大卡")
    p_pk.add_argument("work", help="作品 ID")
    p_pk.add_argument("--out", required=True, help="输出单文件大卡路径")
    p_pk.set_defaults(func=cmd_pack)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
