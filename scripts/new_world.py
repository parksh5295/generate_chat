#!/usr/bin/env python3
"""Create a new world from template."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.paths import TEMPLATE_DIR, WORLDS_ROOT


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("id", help="world folder id")
    parser.add_argument("--title", default="", help="display title (default: id)")
    args = parser.parse_args()
    wid = args.id.strip().replace(" ", "_")
    title = (args.title or wid).strip()
    dest = WORLDS_ROOT / wid
    if dest.exists():
        raise SystemExit("already exists: " + str(dest))

    shutil.copytree(TEMPLATE_DIR / "world", dest)
    md = dest / "world.md"
    md.write_text(
        md.read_text(encoding="utf-8").replace("(세계관 제목)", title),
        encoding="utf-8",
    )
    meta = json.loads((dest / "world.json").read_text(encoding="utf-8"))
    meta["id"] = wid
    meta["title"] = title
    (dest / "world.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("created: " + str(dest))
    print("edit: " + str(md))


if __name__ == "__main__":
    main()
