#!/usr/bin/env python3
"""Create a new story from template and link world/character."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline.paths import STORIES_ROOT, TEMPLATE_DIR, require_character, require_world


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("id", help="story folder id")
    parser.add_argument("--title", default="", help="display title (default: id)")
    parser.add_argument("--world", required=True, help="world id")
    parser.add_argument("--character", required=True, help="primary character id")
    args = parser.parse_args()

    sid = args.id.strip().replace(" ", "_")
    title = (args.title or sid).strip()
    world_id = args.world.strip()
    character_id = args.character.strip()
    require_world(world_id)
    require_character(character_id)

    dest = STORIES_ROOT / sid
    if dest.exists():
        raise SystemExit("already exists: " + str(dest))

    shutil.copytree(TEMPLATE_DIR / "story", dest)
    md = dest / "story.md"
    md.write_text(
        md.read_text(encoding="utf-8").replace("(스토리 제목)", title),
        encoding="utf-8",
    )

    override_name = f"{character_id}.override.json"
    old_override = dest / "cast" / "character.override.json"
    new_override = dest / "cast" / override_name
    if old_override.exists():
        old_override.rename(new_override)
    override = {
        "character_id": character_id,
        "occupation": "",
        "relationship_to_user": "",
        "role_notes": "",
        "appearance_notes": "",
        "extra": {},
    }
    new_override.write_text(
        json.dumps(override, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    meta = json.loads((dest / "story.json").read_text(encoding="utf-8"))
    meta["id"] = sid
    meta["title"] = title
    meta["world_id"] = world_id
    meta["cast"] = [
        {
            "character_id": character_id,
            "role": "",
            "override_path": f"cast/{override_name}",
            "is_user_facing": True,
        }
    ]
    (dest / "story.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    reaction_path = dest / "reaction.json"
    if reaction_path.exists():
        reaction = json.loads(reaction_path.read_text(encoding="utf-8"))
        reaction["facing_character_id"] = character_id
        char_meta = json.loads(
            (require_character(character_id) / "character.json").read_text(encoding="utf-8")
        )
        if not reaction.get("character_display_name"):
            reaction["character_display_name"] = str(char_meta.get("name") or character_id)
        reaction_path.write_text(
            json.dumps(reaction, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print("created: " + str(dest))
    print("edit: " + str(md))
    print("cast user: " + str(dest / "cast" / "user.md"))
    print("reaction: " + str(reaction_path))


if __name__ == "__main__":
    main()
