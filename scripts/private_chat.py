#!/usr/bin/env python3
"""Private persona chat CLI driven by prompt.md."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.chat_session import ChatSession
from src.pipeline.paths import PRIVATE_ROOT


def main() -> None:
    parser = argparse.ArgumentParser(description="Private persona chat (prompt.md driven)")
    parser.add_argument("persona", nargs="?", default="aria", help="personas/private/<name>")
    parser.add_argument("--model", default="rp-gemma")
    parser.add_argument("--no-memory", action="store_true")
    parser.add_argument("--no-world", action="store_true")
    parser.add_argument("--no-relationship", action="store_true")
    args = parser.parse_args()

    print("persona=" + args.persona + " model=" + args.model)
    print("prompt: " + str(PRIVATE_ROOT / args.persona / "prompt.md"))
    print("종료: exit / quit / 종료")
    print("-" * 40)

    session = ChatSession(
        args.persona,
        model=args.model,
        use_memory=not args.no_memory,
        use_world=not args.no_world,
        use_relationship=not args.no_relationship,
    )

    while True:
        try:
            user = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user:
            continue
        if user.lower() in {"exit", "quit", "종료", "q"}:
            break
        reply = session.ask(user)
        print("AI> " + reply)
        print()


if __name__ == "__main__":
    main()
