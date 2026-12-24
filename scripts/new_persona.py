#!/usr/bin/env python3
"""Deprecated: persona folders are replaced by Character/World/Story/Session."""
from __future__ import annotations

import sys


def main() -> None:
    print(
        "new_persona.py 는 deprecated 입니다.\n"
        "대신 다음을 사용하세요:\n"
        "  python scripts/new_character.py <id>\n"
        "  python scripts/new_world.py <id>\n"
        "  python scripts/new_story.py <id> --world <world> --character <char>\n"
        "  python scripts/new_session.py <id> --story <story>\n"
        "  python scripts/private_chat.py --session <id> --provider gemini",
        file=sys.stderr,
    )
    raise SystemExit(2)


if __name__ == "__main__":
    main()
