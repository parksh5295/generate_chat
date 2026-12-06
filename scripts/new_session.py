#!/usr/bin/env python3
"""Create a new play session for a story."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.paths import SESSIONS_ROOT, TEMPLATE_DIR, require_story


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("id", help="session folder id")
    parser.add_argument("--story", required=True, help="story id")
    parser.add_argument("--title", default="", help="session title")
    parser.add_argument("--turn", type=int, default=1, help="turn_cursor")
    args = parser.parse_args()

    sid = args.id.strip().replace(" ", "_")
    story_id = args.story.strip()
    story_path = require_story(story_id)
    story_meta = json.loads((story_path / "story.json").read_text(encoding="utf-8"))
    title = (args.title or story_meta.get("title") or sid).strip()

    dest = SESSIONS_ROOT / sid
    if dest.exists():
        raise SystemExit("already exists: " + str(dest))

    shutil.copytree(TEMPLATE_DIR / "session", dest)
    (dest / "data").mkdir(exist_ok=True)

    session_meta = {
        "id": sid,
        "story_id": story_id,
        "title": title,
        "turn_cursor": args.turn,
        "status": "active",
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    (dest / "session.json").write_text(
        json.dumps(session_meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    state = json.loads((dest / "state.json").read_text(encoding="utf-8"))
    state["story_title"] = story_meta.get("title") or title
    (dest / "state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    chat = dest / "chat.md"
    chat.write_text(
        chat.read_text(encoding="utf-8").replace("(세션 제목)", title),
        encoding="utf-8",
    )

    print("created: " + str(dest))
    print("chat: python scripts/private_chat.py --session " + sid)


if __name__ == "__main__":
    main()
