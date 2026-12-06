#!/usr/bin/env python3
"""Private roleplay chat CLI driven by Character + World + Story + Session."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.llm.env_config import load_dotenv
from src.pipeline.chat_session import ChatSession
from src.pipeline.paths import require_session


def _load_shortcuts(session_path: Path) -> dict[str, str]:
    """Map short alias -> full prompt text. Supports shortcuts.json and shortcuts/*.txt."""
    out: dict[str, str] = {}
    index = session_path / "shortcuts.json"
    if index.exists():
        data = json.loads(index.read_text(encoding="utf-8")) or {}
        for key, rel in data.items():
            p = session_path / str(rel)
            if p.exists():
                out[str(key).lower()] = p.read_text(encoding="utf-8").strip()
    folder = session_path / "shortcuts"
    if folder.is_dir():
        for p in folder.glob("*.txt"):
            out.setdefault(p.stem.lower(), p.read_text(encoding="utf-8").strip())
    return out


def _expand(user: str, shortcuts: dict[str, str]) -> tuple[str, str | None]:
    """Return (text, expanded_alias_or_None)."""
    key = user.strip()
    if key.startswith("/"):
        key = key[1:]
    key_l = key.lower()
    if key_l in {"shortcuts", "단축어", "help"}:
        return user, "__list__"
    if key_l in shortcuts:
        return shortcuts[key_l], key_l
    return user, None


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Session chat (Character + World + Story + Session)"
    )
    parser.add_argument(
        "--session",
        required=True,
        help="personas/private/sessions/<id>",
    )
    parser.add_argument(
        "--provider",
        default="gemini",
        choices=["gemini", "openrouter", "ollama"],
        help="LLM backend (default: gemini cloud API)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="모델 ID (미지정 시 provider 기본값 / .env LLM_MODEL)",
    )
    parser.add_argument("--no-memory", action="store_true", help="memory 검색도 끔")
    parser.add_argument(
        "--save-memory",
        action="store_true",
        help="채팅을 memory.db에 저장 (기본 OFF — 품질 확인 후 켤 것)",
    )
    parser.add_argument("--no-world", action="store_true")
    parser.add_argument(
        "--persist-world",
        action="store_true",
        help="user 행동을 state.json에 기록 (기본 OFF)",
    )
    parser.add_argument("--no-relationship", action="store_true")
    args = parser.parse_args()

    session_path = require_session(args.session)
    shortcuts = _load_shortcuts(session_path)

    try:
        session = ChatSession(
            args.session,
            provider=args.provider,
            model=args.model,
            use_memory=not args.no_memory,
            save_memory=args.save_memory,
            use_world=not args.no_world,
            persist_world=args.persist_world,
            use_relationship=not args.no_relationship,
        )
    except ValueError as e:
        print("CONFIG> " + str(e))
        print("  1) .env.example 을 .env 로 복사")
        print("  2) GEMINI_API_KEY=... 또는 OPENROUTER_API_KEY=... 입력")
        print("  3) https://aistudio.google.com/apikey")
        sys.exit(1)

    print(f"session={args.session} provider={session.provider} model={session.model}")
    print("path: " + str(session_path))
    print(
        "memory save: "
        + ("ON" if args.save_memory else "OFF")
        + " | world persist: "
        + ("ON" if args.persist_world else "OFF")
    )
    if shortcuts:
        print("shortcuts: " + ", ".join(sorted(shortcuts)) + "  (목록: shortcuts)")
        print("  t10n=밤 / t10m=아침 / t10=밤→아침 전체")
    print("종료: exit / quit / 종료")
    print("예:")
    print("  python .\\scripts\\private_chat.py --session last_trip_t10 --provider gemini")
    print(
        "  python .\\scripts\\private_chat.py --session last_trip_t10 "
        "--provider openrouter --model google/gemma-2-9b-it:free"
    )
    print(
        "  python .\\scripts\\private_chat.py --session last_trip_t10 "
        "--provider ollama --model rp-gemma"
    )
    print("-" * 40)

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

        text, alias = _expand(user, shortcuts)
        if alias == "__list__":
            if not shortcuts:
                print("(단축어 없음)")
            else:
                for name in sorted(shortcuts):
                    preview = shortcuts[name].replace("\n", " / ")[:80]
                    print(f"  {name} -> {preview}")
            print()
            continue
        if alias:
            print(f"(shortcut:{alias})")
            print(text)
            print("-" * 20)

        try:
            reply = session.ask(text)
        except Exception as e:
            print("ERROR> " + str(e))
            print()
            continue
        print("AI> " + reply)
        print()


if __name__ == "__main__":
    main()
