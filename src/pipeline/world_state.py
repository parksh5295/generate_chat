"""Session state load/save + prompt injection + light action reflection."""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


DEFAULT_STATE: dict[str, Any] = {
    "story_title": "",
    "location": "",
    "time": "",
    "flags": {},
    "inventory": [],
    "npcs": {},
    "character_states": {},
    "last_user_action": "",
    "notes": [],
}


class WorldState:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.state: dict[str, Any] = deepcopy(DEFAULT_STATE)
        self.load()

    def load(self) -> None:
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            merged = deepcopy(DEFAULT_STATE)
            merged.update(data or {})
            self.state = merged
        else:
            self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.state, ensure_ascii=False, indent=2) + "\n"
        self.path.write_text(payload, encoding="utf-8")

    def as_prompt_block(self, state: dict[str, Any] | None = None) -> str:
        payload = state if state is not None else self.state
        pretty = json.dumps(payload, ensure_ascii=False, indent=2)
        return (
            "[world_state]\n"
            "다음 JSON은 현재 세션 세계 상태다. 사실로 반영해서 답하라.\n"
            + pretty
        )

    def reflect_user_action(self, user_text: str) -> None:
        text = (user_text or "").strip()
        if not text:
            return
        self.state["last_user_action"] = text[:500]
        note = "user: " + text[:200]
        notes = list(self.state.get("notes") or [])
        notes.append(note)
        self.state["notes"] = notes[-30:]
        self.save()

    def apply_patch(self, patch: dict[str, Any] | None) -> None:
        if not patch:
            return
        for key, value in patch.items():
            if key in self.state:
                self.state[key] = value
        self.save()
