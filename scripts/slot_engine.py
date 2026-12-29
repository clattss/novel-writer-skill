#!/usr/bin/env python3
"""
slot_engine.py — 单文件作品大卡自动拆槽 / 按幕装配 / 反向打包引擎

用法:
  1) 自动拆卡入槽:
     python3 scripts/slot_engine.py unpack works/作品大卡.md [--work mybook]
  2) 按幕三槽装配 (输出干净的 Agent 上下文):
     python3 scripts/slot_engine.py assemble --work mybook \
       --slots META,TIMELINE,CHARACTERS,ANCHORS \
       --styles daily-fast \
       --frameworks dialogue-if,anti-ai-audit
  3) 反向打包回单文件大卡:
     python3 scripts/slot_engine.py pack mybook --out works/作品大卡.md
  4) 列出当前可用卡片:
     python3 scripts/slot_engine.py list
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME_DIR = ROOT / ".runtime" / "slots"
STYLES_DIR = ROOT / "styles"
FRAMEWORKS_DIR = ROOT / "frameworks"
WORKS_DIR = ROOT / "works"

SLOT_ORDER = ["META", "TIMELINE", "WORLD", "CHARACTERS", "ANCHORS", "ROADMAP"]
SLOT_TAG_RE = re.compile(r"^\s*<!--\s*@SLOT:([A-Z0-9_]+)\s*-->\s*$", re.MULTILINE)
CHAR_HEADER_RE = re.compile(r"^###\s+(.+)$", re.MULTILINE)

# Fallback mapping when unpacking legacy untagged guides with "## 一、" style headings
LEGACY_HEADING_MAP = [
    (re.compile(r"^##\s*一、"), "TIMELINE"),
    (re.compile(r"^##\s*二、"), "WORLD"),
    (re.compile(r"^##\s*三、"), "CHARACTERS"),
    (re.compile(r"^##\s*四、"), "ANCHORS"),
    (re.compile(r"^##\s*五、"), "ROADMAP"),
]


def parse_master_card(text: str) -> dict[str, str]:
    """Parse a single-file Master Work Card into named slots."""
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
            body = text[start:end].strip()
            slots[name] = body
        return slots

    # Fallback: legacy heading split
    lines = text.splitlines()
    current_slot = "META"
    buffers: dict[str, list[str]] = {current_slot: []}
    for line in lines:
        matched = None
        for pattern, target in LEGACY_HEADING_MAP:
            if pattern.match(line):
                matched = target
                break
        if matched:
            current_slot = matched
            buffers.setdefault(current_slot, [])
        buffers[current_slot].append(line)
    return {k: "\n".join(v).strip() for k, v in buffers.items() if "\n".join(v).strip()}


def extract_character_cards(characters_md: str) -> list[dict[str, str]]:
    """Split ### character subsections into individual character cards."""
    matches = list(CHAR_HEADER_RE.finditer(characters_md))
    cards: list[dict[str, str]] = []
    for idx, m in enumerate(matches):
        title = m.group(1).strip()
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(characters_md)
        body = characters_md[start:end].strip()
        slug = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", title).strip("_")
        cards.append({"id": slug, "title": title, "content": body})
    return cards


def cmd_unpack(args: argparse.Namespace) -> int:
    card_path = Path(args.card).resolve()
    if not card_path.exists():
        print(f"[ERROR] 找不到大卡片文件: {card_path}", file=sys.stderr)
        return 1

    work_id = args.work or card_path.stem.replace("_作品大卡", "")
    text = card_path.read_text(encoding="utf-8")
    slots = parse_master_card(text)

    out_dir = RUNTIME_DIR / work_id
    out_dir.mkdir(parents=True, exist_ok=True)
    char_dir = out_dir / "characters"
    char_dir.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, object] = {
        "work_id": work_id,
        "source": str(card_path),
        "slots": [],
        "characters": [],
    }

    for slot_name, body in slots.items():
        slot_file = out_dir / f"{slot_name.lower()}.md"
        slot_file.write_text(body + "\n", encoding="utf-8")
        if slot_name != "HEADER":
            manifest["slots"].append({"name": slot_name, "file": str(slot_file), "chars": len(body)})

    if "CHARACTERS" in slots:
        char_cards = extract_character_cards(slots["CHARACTERS"])
        for c in char_cards:
            cfile = char_dir / f"{c['id']}.md"
            cfile.write_text(c["content"] + "\n", encoding="utf-8")
            manifest["characters"].append({"id": c["id"], "title": c["title"], "file": str(cfile)})

    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[OK] 已拆卡入槽: {work_id} -> {out_dir}")
    print(f"     槽位 ({len(manifest['slots'])}): {', '.join(s['name'] for s in manifest['slots'])}")
    print(f"     自动提取人物小卡 ({len(manifest['characters'])}): {', '.join(c['title'] for c in manifest['characters'])}")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    work_dir = RUNTIME_DIR / args.work
    if not work_dir.exists():
        print(f"[ERROR] 未找到已拆槽的作品目录: {work_dir}", file=sys.stderr)
        return 1

    parts: list[str] = []
    header_file = work_dir / "header.md"
    if header_file.exists():
        parts.append(header_file.read_text(encoding="utf-8").strip())

    # Pack standard slots in canonical order, plus any custom slots
    existing = {p.stem.upper(): p for p in work_dir.glob("*.md") if p.stem != "header"}
    ordered_names = [s for s in SLOT_ORDER if s in existing] + [
        s for s in sorted(existing) if s not in SLOT_ORDER
    ]

    for name in ordered_names:
        body = existing[name].read_text(encoding="utf-8").strip()
        parts.append(f"<!-- @SLOT:{name} -->\n\n{body}")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n\n---\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"[OK] 已反向打包回单文件大卡: {out_path} ({len(ordered_names)} 个卡槽)")
    return 0


def cmd_assemble(args: argparse.Namespace) -> int:
    sections: list[str] = []
    sections.append("# 本幕三槽装配上下文\n")

    # 1. Work slots
    if args.work:
        work_dir = RUNTIME_DIR / args.work
        if not work_dir.exists():
            # Try auto-unpacking from works/
            candidates = list(WORKS_DIR.glob(f"*{args.work}*.md"))
            if candidates:
                unpack_ns = argparse.Namespace(card=str(candidates[0]), work=args.work)
                cmd_unpack(unpack_ns)
            else:
                print(f"[ERROR] 作品槽未拆卡且 works/ 下无匹配文件: {args.work}", file=sys.stderr)
                return 1

        req_slots = [s.strip().upper() for s in args.slots.split(",") if s.strip()]
        for slot in req_slots:
            f = work_dir / f"{slot.lower()}.md"
            if f.exists():
                sections.append(f"## [作品槽 · {args.work} / {slot}]\n\n" + f.read_text(encoding="utf-8").strip())
            else:
                print(f"[WARN] 缺少槽位 {slot}，已跳过", file=sys.stderr)

        if args.characters:
            req_chars = [c.strip() for c in args.characters.split(",") if c.strip()]
            char_dir = work_dir / "characters"
            for rc in req_chars:
                matched = [p for p in char_dir.glob("*.md") if rc in p.stem]
                for mp in matched:
                    sections.append(f"## [登场人物卡 · {mp.stem}]\n\n" + mp.read_text(encoding="utf-8").strip())

    # 2. Plot frameworks
    if args.frameworks:
        for fw in [x.strip() for x in args.frameworks.split(",") if x.strip()]:
            f = FRAMEWORKS_DIR / f"{fw}.md"
            if f.exists():
                sections.append(f"## [情节框架槽 · {fw}]\n\n" + f.read_text(encoding="utf-8").strip())
            else:
                print(f"[WARN] 找不到框架卡: {fw}", file=sys.stderr)

    # 3. Style cards
    if args.styles:
        for st in [x.strip() for x in args.styles.split(",") if x.strip()]:
            f = STYLES_DIR / f"{st}.md"
            if f.exists():
                sections.append(f"## [文风卡片槽 · {st}]\n\n" + f.read_text(encoding="utf-8").strip())
            else:
                print(f"[WARN] 找不到文风卡: {st}", file=sys.stderr)

    output = "\n\n---\n\n".join(sections) + "\n"
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(output, encoding="utf-8")
        print(f"[OK] 已输出装配包: {out_p} ({len(output)} 字符)")
    else:
        print(output)
    return 0


def cmd_list(_args: argparse.Namespace) -> int:
    print("== 底槽: 文风卡片 (styles/) ==")
    for p in sorted(STYLES_DIR.glob("*.md")):
        print(f"  - {p.stem}")
    print("\n== 中槽: 情节框架 (frameworks/) ==")
    for p in sorted(FRAMEWORKS_DIR.glob("*.md")):
        print(f"  - {p.stem}")
    print("\n== 顶槽: 作品大卡 (works/) ==")
    for p in sorted(WORKS_DIR.glob("*.md")):
        print(f"  - {p.name}")
    if RUNTIME_DIR.exists():
        print("\n== 已拆槽运行时缓存 (.runtime/slots/) ==")
        for d in sorted(RUNTIME_DIR.iterdir()):
            if d.is_dir():
                print(f"  - {d.name}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NovelFlow 单文件大卡自动拆槽与三槽装配引擎")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_unp = sub.add_parser("unpack", help="读取单文件大卡片并自动按标签拆入卡槽")
    p_unp.add_argument("card", help="大卡片 .md 文件路径")
    p_unp.add_argument("--work", help="可选：指定作品槽 ID（默认取文件名）")
    p_unp.set_defaults(func=cmd_unpack)

    p_pack = sub.add_parser("pack", help="将拆槽后的小卡反向合并回单文件大卡")
    p_pack.add_argument("work", help="作品槽 ID")
    p_pack.add_argument("--out", required=True, help="输出单文件大卡路径")
    p_pack.set_defaults(func=cmd_pack)

    p_asm = sub.add_parser("assemble", help="按当前幕需求拼装指定槽位 + 框架 + 文风卡")
    p_asm.add_argument("--work", help="作品槽 ID")
    p_asm.add_argument("--slots", default="META,TIMELINE,ANCHORS", help="逗号分隔的槽位名")
    p_asm.add_argument("--characters", default="", help="逗号分隔的登场人物关键词")
    p_asm.add_argument("--styles", default="daily-fast", help="逗号分隔的文风卡片 ID")
    p_asm.add_argument("--frameworks", default="dialogue-if,anti-ai-audit", help="逗号分隔的框架卡 ID")
    p_asm.add_argument("--out", help="可选：写入指定文件（默认打印到 stdout）")
    p_asm.set_defaults(func=cmd_assemble)

    p_ls = sub.add_parser("list", help="列出全部可用文风卡、框架卡与作品大卡")
    p_ls.set_defaults(func=cmd_list)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
