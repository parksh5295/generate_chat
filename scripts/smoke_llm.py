#!/usr/bin/env python3
"""Verify provider wiring without requiring a live key (unless --live)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.llm.env_config import get_env, load_dotenv
from src.llm.openrouter_client import assert_model_allowed
from src.llm.provider_manager import create_client


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="실제 API 한 번 호출")
    parser.add_argument("--provider", default="gemini")
    parser.add_argument("--model", default=None)
    args = parser.parse_args()

    # Blocklist
    try:
        assert_model_allowed("qwen/qwen-2.5-7b-instruct:free")
        print("FAIL: blocklist did not catch qwen")
        sys.exit(1)
    except ValueError:
        print("OK blocklist rejects qwen")

    if not args.live:
        print("OK import/provider_manager (dry-run). Live test: --live --provider gemini")
        key = get_env("GEMINI_API_KEY", "GOOGLE_API_KEY")
        print("GEMINI_API_KEY set:" + (" yes" if key else " no"))
        return

    client = create_client(args.provider, args.model)
    result = client.chat(
        [
            {"role": "system", "content": "한 문장만 답하라."},
            {"role": "user", "content": "안녕, 짧게 인사해줘."},
        ],
        temperature=0.3,
    )
    print(f"provider={getattr(client, 'model', '')}")
    print("content:", (result.get("content") or "")[:300])


if __name__ == "__main__":
    main()
