#!/usr/bin/env python3
"""Create a new private persona from template."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.paths import PRIVATE_ROOT, TEMPLATE_DIR


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="new persona folder name")
    args = parser.parse_args()
    name = args.name.strip().replace(" ", "_")
    dest = PRIVATE_ROOT / name
    if dest.exists():
        raise SystemExit("already exists: " + str(dest))
    shutil.copytree(TEMPLATE_DIR, dest, ignore=shutil.ignore_patterns("README.md"))
    (dest / "data").mkdir(exist_ok=True)
    prompt = dest / "prompt.md"
    text = prompt.read_text(encoding="utf-8").replace("(이름)", name)
    prompt.write_text(text, encoding="utf-8")
    print("created: " + str(dest))
    print("edit: " + str(prompt))
    print("chat: python scripts/private_chat.py " + name)


if __name__ == "__main__":
    main()
