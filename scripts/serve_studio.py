#!/usr/bin/env python3
"""
serve_studio.py — 本地桌面端零依赖启动器

运行后在本地打开 NovelFlow 可视化卡片工作台 (studio/index.html)，
并提供简易 REST API 让网页直接读取/保存本仓库下的 styles/、frameworks/、works/。

用法:
  python3 scripts/serve_studio.py --port 8765
"""

from __future__ import annotations

import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from slot_engine import FRAMEWORKS_DIR, ROOT, STYLES_DIR, WORKS_DIR, extract_character_cards, parse_master_card

STUDIO_DIR = ROOT / "studio"


def read_md_collection(directory: Path) -> list[dict[str, str]]:
    items = []
    if not directory.exists():
        return items
    for p in sorted(directory.glob("*.md")):
        content = p.read_text(encoding="utf-8")
        first_h1 = next((ln[2:].strip() for ln in content.splitlines() if ln.startswith("# ")), p.stem)
        items.append({"id": p.stem, "title": first_h1, "filename": p.name, "content": content})
    return items


class StudioHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STUDIO_DIR), **kwargs)

    def _send_json(self, data: object, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/cards":
            works = []
            for item in read_md_collection(WORKS_DIR):
                slots = parse_master_card(item["content"])
                chars = extract_character_cards(slots.get("CHARACTERS", ""))
                works.append({**item, "slots": slots, "characters": chars})
            self._send_json(
                {
                    "styles": read_md_collection(STYLES_DIR),
                    "frameworks": read_md_collection(FRAMEWORKS_DIR),
                    "works": works,
                }
            )
            return
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if parsed.path == "/api/save-card":
            category = body.get("category")
            card_id = body.get("id", "").strip()
            content = body.get("content", "")
            target_dir = {"style": STYLES_DIR, "framework": FRAMEWORKS_DIR, "work": WORKS_DIR}.get(category)
            if not target_dir or not card_id or "/" in card_id or "\\" in card_id or ".." in card_id:
                self._send_json({"error": "Invalid category or card id"}, status=400)
                return
            target_dir.mkdir(parents=True, exist_ok=True)
            out_file = target_dir / f"{card_id}.md"
            out_file.write_text(content, encoding="utf-8")
            self._send_json({"ok": True, "path": str(out_file)})
            return

        self._send_json({"error": "Not found"}, status=404)


def main() -> int:
    parser = argparse.ArgumentParser(description="启动 NovelFlow 本地可视化卡片工作台")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), StudioHandler)
    print(f"NovelFlow Studio running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
