"""Load story-scoped reaction / format rules (no story hardcoding in engine)."""
from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")) or {}


DEFAULT_REACTION: dict[str, Any] = {
    "facing_character_id": "",
    "character_display_name": "",
    "character_short_name": "",
    "user_display_name": "사용자",
    "user_state_key": "user",
    "dialogue_prefixes": [],
    "asleep": {
        "flag": "",
        "mood": "asleep",
        "check_aware_false": True,
    },
    "secrets": {
        "markers": [],
        "leak_pronouns": ["나는", "내가"],
    },
    "narration": {
        "min_sentences": 4,
        "min_chars": 180,
        "style_hard": [
            "나레이션 본문 6~12문장(필수). 대사만 짧게.",
            "캐릭터 대사 = 입력의 지정 접두 줄만. 그 외 대사는 사용자.",
            "화자·행동을 한 줄에 섞지 말 것. 대사 줄 / 행동 줄 / 나레이션 줄을 분리.",
            "`[장면…]` 지시문·헤더·INFO를 본문에 다시 쓰지 말 것.",
            "입력에 이미 있는 캐릭터 대사를 그대로 반복하지 말 것. 그 다음 반응만 쓸 것.",
        ],
        "input_contract": [
            "AI = 채팅 상대 캐릭터({character})만 연기한다.",
            "`[USER]/{user}` = 사용자({user})의 대사·행동·나레이션·속마음.",
            "캐릭터 대사로 써도 되는 줄 = 입력의 지정 접두만. 그 외 따옴표·독백은 {user}.",
            "`*…*`=사용자 행동, `@…`=사용자 나레이션/속마음.",
            "나레이션 본문 **6~12문장**. 대사만 짧게. 헤더/INFO/`@``*`/번호 설명 출력 금지(시스템이 포맷 부착).",
        ],
    },
    "scene_transitions": [],
    "speaker_guard": {
        "character_act_patterns": [],
        "user_dialogue_patterns": [],
        "mashup_line_pattern": "",
        "mashup_flat_pattern": "",
        "split_pattern": "",
        "split_subject_prefix": "",
    },
    "retry": {
        "asleep_hijack_markers": [],
        "correction": (
            "이전 답은 실패다. 화자 배정을 고쳐라.\n"
            "1) 소설 나레이션 6~12문장.\n"
            "2) 캐릭터 접두 없는 대사는 전부 사용자 — 단독 줄.\n"
            "3) 캐릭터 행동은 다음 줄, 주어=캐릭터.\n"
            "4) 비밀을 캐릭터가 알거나 말하면 안 된다.\n"
            "5) 헤더/INFO/[장면]/입력 캐릭터 대사 반복 금지. 본문만."
        ),
    },
    "format": {
        "status_tag_asleep": "",
        "status_tag_awake": "",
        "thought_asleep": "😴 (잠듦, 인지 없음)",
        "thought_awake": "…",
        "empty_body_asleep": "",
        "empty_body_awake": "…",
        "strip_name_prefixes": [],
        "strip_status_prefixes": [],
    },
}


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(base)
    for key, value in (overlay or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = deepcopy(value)
    return out


@dataclass
class ReactionConfig:
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def facing_character_id(self) -> str:
        return str(self.raw.get("facing_character_id") or "")

    @property
    def character_display_name(self) -> str:
        return str(self.raw.get("character_display_name") or self.facing_character_id or "캐릭터")

    @property
    def character_short_name(self) -> str:
        return str(
            self.raw.get("character_short_name")
            or self.character_display_name
        )

    @property
    def user_display_name(self) -> str:
        return str(self.raw.get("user_display_name") or "사용자")

    @property
    def user_state_key(self) -> str:
        return str(self.raw.get("user_state_key") or "user")

    @property
    def dialogue_prefixes(self) -> list[str]:
        return [str(p) for p in (self.raw.get("dialogue_prefixes") or []) if p]

    @property
    def asleep(self) -> dict[str, Any]:
        return dict(self.raw.get("asleep") or {})

    @property
    def secrets(self) -> dict[str, Any]:
        return dict(self.raw.get("secrets") or {})

    @property
    def narration(self) -> dict[str, Any]:
        return dict(self.raw.get("narration") or {})

    @property
    def scene_transitions(self) -> list[dict[str, Any]]:
        return list(self.raw.get("scene_transitions") or [])

    @property
    def speaker_guard(self) -> dict[str, Any]:
        return dict(self.raw.get("speaker_guard") or {})

    @property
    def retry(self) -> dict[str, Any]:
        return dict(self.raw.get("retry") or {})

    @property
    def format(self) -> dict[str, Any]:
        return dict(self.raw.get("format") or {})

    def fill(self, text: str) -> str:
        return (
            (text or "")
            .replace("{character}", self.character_display_name)
            .replace("{short}", self.character_short_name)
            .replace("{user}", self.user_display_name)
            .replace("{prefixes}", " / ".join(f"`{p}`" for p in self.dialogue_prefixes) or "(없음)")
        )


def load_reaction_config(
    story_dir: Path,
    *,
    story_meta: dict[str, Any] | None = None,
    character_meta: dict[str, Any] | None = None,
    user_doc: str = "",
) -> ReactionConfig:
    """Load stories/<id>/reaction.json, optionally overlay story.json.engine."""
    story_meta = story_meta or {}
    character_meta = character_meta or {}

    merged = deepcopy(DEFAULT_REACTION)
    file_cfg = _read_json(Path(story_dir) / "reaction.json")
    if file_cfg:
        merged = _deep_merge(merged, file_cfg)
    engine_inline = story_meta.get("engine") or story_meta.get("reaction")
    if isinstance(engine_inline, dict) and engine_inline:
        merged = _deep_merge(merged, engine_inline)

    # Fill identity gaps from cast / character.json / user.md
    if not merged.get("facing_character_id"):
        for entry in story_meta.get("cast") or []:
            if entry.get("is_user_facing") or not merged.get("facing_character_id"):
                cid = str(entry.get("character_id") or "").strip()
                if cid:
                    merged["facing_character_id"] = cid
                    if entry.get("is_user_facing"):
                        break

    if not merged.get("character_display_name"):
        merged["character_display_name"] = str(
            character_meta.get("name") or merged.get("facing_character_id") or ""
        )

    if not merged.get("user_display_name") or merged.get("user_display_name") == "사용자":
        for line in (user_doc or "").splitlines()[:20]:
            if "이름:" in line or "이름 :" in line:
                name = line.split(":", 1)[-1].strip()
                # strip parenthetical nicknames like "이혜성 (혜성)"
                if name:
                    merged["user_display_name"] = name.split("(")[0].strip() or name
                break

    if not merged.get("dialogue_prefixes") and merged.get("character_short_name"):
        short = str(merged["character_short_name"])
        merged["dialogue_prefixes"] = [f"{short}:", f"{short}｜"]

    fmt = merged.setdefault("format", {})
    short = str(merged.get("character_short_name") or "")
    char_name = str(merged.get("character_display_name") or "")
    user_name = str(merged.get("user_display_name") or "사용자")
    if short and not fmt.get("status_tag_asleep"):
        fmt["status_tag_asleep"] = f"{short}::잠듦"
    if short and not fmt.get("status_tag_awake"):
        fmt["status_tag_awake"] = f"{short}::일반"
    prefixes = list(fmt.get("strip_name_prefixes") or [])
    for p in (f"{user_name}:", f"{char_name}:", f"{short}:" if short else ""):
        if p and p not in prefixes:
            prefixes.append(p)
    fmt["strip_name_prefixes"] = prefixes
    status_prefixes = list(fmt.get("strip_status_prefixes") or [])
    if short:
        tag = f"{short}::"
        if tag not in status_prefixes:
            status_prefixes.append(tag)
    fmt["strip_status_prefixes"] = status_prefixes

    asleep = merged.setdefault("asleep", {})
    if not asleep.get("flag") and merged.get("facing_character_id"):
        # conventional default; stories should set explicitly when needed
        asleep["flag"] = f"{merged['facing_character_id']}_asleep"

    return ReactionConfig(raw=merged)
