"""SQLite long-term memory for local character chat."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "memory.db"


@dataclass
class MemoryItem:
    id: int
    kind: str
    content: str
    importance: float
    created_at: str


class MemoryManager:
    def __init__(self, db_path: Path | str = DEFAULT_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    importance REAL NOT NULL DEFAULT 0.5,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def add_memory(self, content: str, kind: str = "fact", importance: float = 0.5) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO memories(kind, content, importance, created_at) VALUES (?, ?, ?, ?)",
                (kind, content, importance, now),
            )
            return int(cur.lastrowid)

    def add_message(self, role: str, content: str) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO messages(role, content, created_at) VALUES (?, ?, ?)",
                (role, content, now),
            )
            return int(cur.lastrowid)

    def search(self, query: str, limit: int = 5) -> list[MemoryItem]:
        q = f"%{query}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, kind, content, importance, created_at
                FROM memories
                WHERE content LIKE ?
                ORDER BY importance DESC, id DESC
                LIMIT ?
                """,
                (q, limit),
            ).fetchall()
        return [MemoryItem(**dict(r)) for r in rows]

    def recent_messages(self, limit: int = 20) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT role, content, created_at FROM messages ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def seed_examples(self, items: Iterable[tuple[str, str, float]]) -> None:
        for kind, content, importance in items:
            self.add_memory(content, kind=kind, importance=importance)