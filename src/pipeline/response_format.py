"""Build story-chat chrome (header/INFO) in code so small models don't echo instructions."""
from __future__ import annotations

import re
from typing import Any

from src.pipeline.reaction_config import ReactionConfig


_BAD_META = (
    "1) 헤더",
    "2) INFO",
    "3) 본문",
    "4) 맨 아래",
    "헤더 한 줄",
    "하단 INFO",
    "👕 - …",
    "🏃 - …",
    "완성 예시",
    "번호나",
)


def looks_like_format_echo(text: str) -> bool:
    t = text or ""
    return any(m in t for m in _BAD_META)


def extract_narrative(text: str, reaction: ReactionConfig | None = None) -> str:
    """Strip accidental format scaffolding; keep prose if possible."""
    raw = (text or "").strip()
    if not raw:
        return ""

    raw = re.sub(r"```.*?```", "", raw, flags=re.S)

    name_prefixes = []
    status_prefixes = []
    if reaction is not None:
        name_prefixes = list(reaction.format.get("strip_name_prefixes") or [])
        status_prefixes = list(reaction.format.get("strip_status_prefixes") or [])
        if reaction.user_display_name:
            p = f"{reaction.user_display_name}:"
            if p not in name_prefixes:
                name_prefixes.append(p)
        if reaction.character_display_name:
            p = f"{reaction.character_display_name}:"
            if p not in name_prefixes:
                name_prefixes.append(p)

    lines = raw.splitlines()
    kept: list[str] = []
    for line in lines:
        s = line.strip()
        if not s:
            if kept and kept[-1] != "":
                kept.append("")
            continue
        if re.match(r"^[0-9]+\)\s*", s):
            continue
        if s.startswith("—[") or s == "INFO":
            continue
        if s.startswith("💭"):
            continue
        if any(s.startswith(p) for p in status_prefixes):
            continue
        if any(s.startswith(p) for p in name_prefixes):
            continue
        if "👕" in s or "🏃" in s:
            continue
        if re.match(r"^\[장면\d+", s) or s.startswith("[scene"):
            continue
        if "사용자 이름은" in s or "스토리의 user" in s:
            continue
        if s.startswith("`") and s.endswith("`") and len(s) < 80:
            continue
        kept.append(line.rstrip())

    prose = "\n".join(kept).strip()
    prose = re.sub(r"\n{3,}", "\n\n", prose)
    return prose


def _char_state(state: dict[str, Any], key: str) -> dict[str, Any]:
    cs = state.get("character_states") or {}
    return dict(cs.get(key) or {})


def format_story_reply(
    narrative: str,
    *,
    state: dict[str, Any] | None,
    reaction: ReactionConfig,
) -> str:
    st = state or {}
    flags = st.get("flags") or {}
    turn = int(flags.get("chat_progress_turn") or 0) + 1
    location = st.get("location") or ""
    time = st.get("time") or ""

    user_name = reaction.user_display_name
    character_name = reaction.character_display_name
    char_key = reaction.facing_character_id
    user_key = reaction.user_state_key

    char = _char_state(st, char_key)
    user = _char_state(st, user_key)

    asleep_flag = str(reaction.asleep.get("flag") or "")
    asleep_mood = str(reaction.asleep.get("mood") or "asleep")
    char_asleep = bool(
        (asleep_flag and flags.get(asleep_flag))
        or char.get("aware") is False
        or char.get("mood") == asleep_mood
    )

    fmt = reaction.format
    thought = (
        str(fmt.get("thought_asleep") or "😴 (잠듦, 인지 없음)")
        if char_asleep
        else str(fmt.get("thought_awake") or "…")
    )
    tag = (
        str(fmt.get("status_tag_asleep") or f"{reaction.character_short_name}::잠듦")
        if char_asleep
        else str(fmt.get("status_tag_awake") or f"{reaction.character_short_name}::일반")
    )

    char_outfit = char.get("outfit") or (st.get("npcs") or {}).get(character_name) or ""
    user_outfit = user.get("outfit") or (st.get("npcs") or {}).get(user_name) or ""
    char_pos = char.get("position") or ""
    user_pos = user.get("position") or ""
    if char_asleep:
        char_act = (
            f"{char_pos}에서 깊이 잠듦, 움직임 없음"
            if char_pos
            else "깊이 잠듦, 움직임 없음"
        )
    else:
        char_act = char_pos or "…"
    user_act = user_pos or "…"

    body = (narrative or "").strip()
    if not body:
        if char_asleep:
            body = str(fmt.get("empty_body_asleep") or "…")
        else:
            body = str(fmt.get("empty_body_awake") or "…")

    header = f"—[T:{turn}｜{time}｜{location}｜🌙]"
    return "\n".join(
        [
            header,
            "",
            "INFO",
            f"💭: {thought}",
            tag,
            "",
            body,
            "",
            "INFO",
            f"{user_name}:",
            f"👕 - {user_outfit}",
            f"🏃 - {user_act}",
            f"{character_name}:",
            f"👕 - {char_outfit}",
            f"🏃 - {char_act}",
        ]
    )
