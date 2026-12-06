"""Build story-chat chrome (header/INFO) in code so small models don't echo instructions."""
from __future__ import annotations

import re
from typing import Any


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


def extract_narrative(text: str) -> str:
    """Strip accidental format scaffolding; keep prose if possible."""
    raw = (text or "").strip()
    if not raw:
        return ""

    # Drop fenced leftover blocks that are only placeholders
    raw = re.sub(r"```.*?```", "", raw, flags=re.S)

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
        if s.startswith("💭") or s.startswith("세진::"):
            continue
        if s.startswith("이혜성:") or s.startswith("한세진:"):
            continue
        if "👕" in s or "🏃" in s:
            continue
        # 입력용 장면 지시문 에코 제거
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
    user_name: str = "이혜성",
    character_name: str = "한세진",
) -> str:
    st = state or {}
    flags = st.get("flags") or {}
    turn = int(flags.get("chat_progress_turn") or 0) + 1
    location = st.get("location") or ""
    time = st.get("time") or ""

    sejin = _char_state(st, "han_sejin")
    user = _char_state(st, "user")
    sejin_asleep = bool(flags.get("sejin_asleep") or sejin.get("aware") is False or sejin.get("mood") == "asleep")

    thought = "😴 (잠듦, 인지 없음)" if sejin_asleep else "…"
    tag = "세진::잠듦" if sejin_asleep else "세진::일반"

    sejin_outfit = sejin.get("outfit") or (st.get("npcs") or {}).get("한세진") or ""
    user_outfit = user.get("outfit") or (st.get("npcs") or {}).get(user_name) or ""
    sejin_pos = sejin.get("position") or ""
    user_pos = user.get("position") or ""
    if sejin_asleep:
        sejin_act = (
            f"{sejin_pos}에서 깊이 잠듦, 움직임 없음"
            if sejin_pos
            else "깊이 잠듦, 움직임 없음"
        )
    else:
        sejin_act = sejin_pos or "…"
    user_act = user_pos or "…"

    body = (narrative or "").strip()
    if not body:
        body = (
            "소파 쪽에서는 고르고 낮은 숨소리만 이어졌다. "
            "세진은 깊은 잠에 빠져 방 안의 기척에 반응하지 않았다."
            if sejin_asleep
            else "…"
        )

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
            f"👕 - {sejin_outfit}",
            f"🏃 - {sejin_act}",
        ]
    )
