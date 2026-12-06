#!/usr/bin/env python3
"""Create a new character from template."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.paths import CHARACTERS_ROOT, TEMPLATE_DIR


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("id", help="character folder id")
    parser.add_argument("--name", default="", help="display name (default: id)")
    args = parser.parse_args()
    cid = args.id.strip().replace(" ", "_")
    name = (args.name or cid).strip()
    dest = CHARACTERS_ROOT / cid
    if dest.exists():
        raise SystemExit("already exists: " + str(dest))

    src = TEMPLATE_DIR / "character"
    shutil.copytree(src, dest)
    (dest / "assets").mkdir(exist_ok=True)

    md = dest / "character.md"
    md.write_text(
        md.read_text(encoding="utf-8").replace("(이름)", name),
        encoding="utf-8",
    )
    meta = json.loads((dest / "character.json").read_text(encoding="utf-8"))
    meta["id"] = cid
    meta["name"] = name
    (dest / "character.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("created: " + str(dest))
    print("edit: " + str(md))


if __name__ == "__main__":
    main()
