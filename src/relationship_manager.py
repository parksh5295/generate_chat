"""Relationship / affection state manager."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "relationship.db"


@dataclass
class RelationshipState:
    affection: float = 50.0
    trust: float = 50.0
    mood: str = "calm"
    updated_at: str = ""

    def clamp(self) -> None:
        self.affection = max(0.0, min(100.0, self.affection))
        self.trust = max(0.0, min(100.0, self.trust))


class RelationshipManager:
    def __init__(self, db_path: Path | str = DEFAULT_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        if self.get() is None:
            self.reset()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS relationship (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    affection REAL NOT NULL,
                    trust REAL NOT NULL,
                    mood TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS relationship_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    delta_affection REAL NOT NULL,
                    delta_trust REAL NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def reset(self) -> RelationshipState:
        state = RelationshipState(updated_at=datetime.now(timezone.utc).isoformat())
        with self._connect() as conn:
            conn.execute("DELETE FROM relationship")
            conn.execute(
                "INSERT INTO relationship(id, affection, trust, mood, updated_at) VALUES (1, ?, ?, ?, ?)",
                (state.affection, state.trust, state.mood, state.updated_at),
            )
        return state

    def get(self) -> RelationshipState | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT affection, trust, mood, updated_at FROM relationship WHERE id = 1"
            ).fetchone()
        if not row:
            return None
        return RelationshipState(*row)

    def apply(self, delta_affection: float = 0.0, delta_trust: float = 0.0, reason: str = "", mood: str | None = None) -> RelationshipState:
        state = self.get() or self.reset()
        state.affection += delta_affection
        state.trust += delta_trust
        if mood:
            state.mood = mood
        state.clamp()
        state.updated_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE relationship SET affection=?, trust=?, mood=?, updated_at=? WHERE id=1",
                (state.affection, state.trust, state.mood, state.updated_at),
            )
            conn.execute(
                "INSERT INTO relationship_events(delta_affection, delta_trust, reason, created_at) VALUES (?, ?, ?, ?)",
                (delta_affection, delta_trust, reason, state.updated_at),
            )
        return state

    def to_prompt_block(self) -> str:
        state = self.get() or self.reset()
        return (
            f"[relationship] affection={state.affection:.1f}/100, "
            f"trust={state.trust:.1f}/100, mood={state.mood}"
        )

    def dump_json(self) -> str:
        return json.dumps(asdict(self.get() or self.reset()), ensure_ascii=False, indent=2)