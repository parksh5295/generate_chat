"""Assemble system prompt from Character + World + Story + Session layers."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.pipeline.paths import (
    require_character,
    require_session,
    require_story,
    require_world,
)
from src.pipeline.reaction_config import ReactionConfig, load_reaction_config
from src.pipeline.reaction_controller import ReactionController
from src.pipeline.world_state import WorldState


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")) or {}


def _format_override(override: dict[str, Any]) -> str:
    if not override:
        return ""
    lines = ["[character_override]"]
    mapping = [
        ("occupation", "직업"),
        ("relationship_to_user", "사용자와의 관계"),
        ("role_notes", "역할 메모"),
        ("appearance_notes", "외형 메모"),
    ]
    for key, label in mapping:
        value = override.get(key)
        if value:
            lines.append(f"- {label}: {value}")
    extra = override.get("extra") or {}
    for key, value in extra.items():
        if value:
            lines.append(f"- {key}: {value}")
    return "\n".join(lines) if len(lines) > 1 else ""


@dataclass
class AssembledPrompt:
    session_id: str
    story_id: str
    world_id: str
    character_ids: list[str] = field(default_factory=list)
    session_dir: Path | None = None
    story_dir: Path | None = None
    world_dir: Path | None = None
    state: WorldState | None = None
    session_meta: dict[str, Any] = field(default_factory=dict)
    story_meta: dict[str, Any] = field(default_factory=dict)
    system_prompt: str = ""
    user_display_name: str = "사용자"
    reaction: ReactionConfig | None = None


class PromptAssembler:
    """Load Character / World / Story / Session and build a system prompt."""

    def load_session(self, session_id: str) -> AssembledPrompt:
        sdir = require_session(session_id)
        session_meta = _read_json(sdir / "session.json")
        story_id = str(session_meta.get("story_id") or "").strip()
        if not story_id:
            raise ValueError(f"session.json에 story_id 없음: {sdir / 'session.json'}")

        story_path = require_story(story_id)
        story_meta = _read_json(story_path / "story.json")
        world_id = str(story_meta.get("world_id") or "").strip()
        if not world_id:
            raise ValueError(f"story.json에 world_id 없음: {story_path / 'story.json'}")

        world_path = require_world(world_id)
        cast = list(story_meta.get("cast") or [])
        character_ids: list[str] = []
        character_blocks: list[str] = []
        primary_character_meta: dict[str, Any] = {}

        for entry in cast:
            cid = str(entry.get("character_id") or "").strip()
            if not cid:
                continue
            character_ids.append(cid)
            cdir = require_character(cid)
            cmeta = _read_json(cdir / "character.json")
            if entry.get("is_user_facing") or not primary_character_meta:
                primary_character_meta = cmeta
            block_parts = [_read_text(cdir / "character.md")]
            override_rel = str(entry.get("override_path") or f"cast/{cid}.override.json")
            override = _read_json(story_path / override_rel)
            formatted = _format_override(override)
            if formatted:
                block_parts.append(formatted)
            role = str(entry.get("role") or "").strip()
            if role:
                block_parts.append(f"[cast_role]\n- role: {role}")
            character_blocks.append("\n\n".join(p for p in block_parts if p))

        world_doc = _read_text(world_path / "world.md")
        story_doc = _read_text(story_path / "story.md")
        user_doc = _read_text(story_path / "cast" / "user.md")
        rules = list(story_meta.get("rules") or [])

        state_path = sdir / "state.json"
        state = WorldState(state_path)

        reaction = load_reaction_config(
            story_path,
            story_meta=story_meta,
            character_meta=primary_character_meta,
            user_doc=user_doc,
        )
        controller = ReactionController(reaction)
        user_name = reaction.user_display_name

        parts: list[str] = [controller.input_contract_block()]
        if character_blocks:
            parts.append("[character]\n" + "\n\n---\n\n".join(character_blocks))
        if world_doc:
            parts.append("[world_lore]\n" + world_doc)
        if story_doc:
            parts.append("[story]\n" + story_doc)
        if rules:
            rule_lines = "\n".join(f"- {r}" for r in rules)
            parts.append("[story_rules]\n" + rule_lines)
        if user_doc:
            parts.append("[user_persona]\n" + user_doc)

        turn = session_meta.get("turn_cursor")
        status = session_meta.get("status")
        session_notes = []
        if turn is not None:
            session_notes.append(f"- turn_cursor: {turn}")
        if status:
            session_notes.append(f"- status: {status}")
        title = session_meta.get("title") or story_meta.get("title") or session_id
        session_notes.append(f"- session: {title}")
        parts.append("[session_meta]\n" + "\n".join(session_notes))

        return AssembledPrompt(
            session_id=session_id,
            story_id=story_id,
            world_id=world_id,
            character_ids=character_ids,
            session_dir=sdir,
            story_dir=story_path,
            world_dir=world_path,
            state=state,
            session_meta=session_meta,
            story_meta=story_meta,
            system_prompt="\n\n".join(parts),
            user_display_name=user_name,
            reaction=reaction,
        )
