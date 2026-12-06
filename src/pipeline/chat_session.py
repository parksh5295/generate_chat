"""Private persona chat pipeline: prompt.md + world_state + memory + Ollama."""
from __future__ import annotations

from src.memory_manager import MemoryManager
from src.relationship_manager import RelationshipManager
from src.pipeline.ollama_client import OllamaClient
from src.pipeline.paths import require_persona
from src.pipeline.world_state import WorldState


class ChatSession:
    def __init__(
        self,
        persona: str,
        *,
        model: str = "rp-gemma",
        use_memory: bool = True,
        use_world: bool = True,
        use_relationship: bool = True,
    ) -> None:
        self.persona = persona
        self.dir = require_persona(persona)
        self.prompt = (self.dir / "prompt.md").read_text(encoding="utf-8").strip()
        self.world_doc = ""
        world_md = self.dir / "world.md"
        if world_md.exists():
            self.world_doc = world_md.read_text(encoding="utf-8").strip()
        self.user_doc = ""
        user_md = self.dir / "user.md"
        if user_md.exists():
            self.user_doc = user_md.read_text(encoding="utf-8").strip()

        data_dir = self.dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)

        self.world = WorldState(self.dir / "world_state.json") if use_world else None
        self.memory = MemoryManager(data_dir / "memory.db") if use_memory else None
        self.relationship = (
            RelationshipManager(data_dir / "relationship.db") if use_relationship else None
        )
        self.client = OllamaClient(model=model)
        self.history: list[dict[str, str]] = []

    def _system_message(self, user_text: str) -> str:
        parts = [self.prompt]
        if self.world_doc:
            parts.append("[world_lore]\n" + self.world_doc)
        if self.user_doc:
            parts.append("[user_persona]\n" + self.user_doc)
        if self.world:
            parts.append(self.world.as_prompt_block())
        if self.relationship:
            parts.append(self.relationship.to_prompt_block())
        if self.memory:
            hits = self.memory.search(user_text, limit=5)
            if hits:
                mem_lines = ["- (" + h.kind + ") " + h.content for h in hits]
                parts.append("[memory]\n" + "\n".join(mem_lines))
        return "\n\n".join(parts)

    def ask(self, user_text: str) -> str:
        user_text = (user_text or "").strip()
        if not user_text:
            return ""

        if self.world:
            self.world.reflect_user_action(user_text)

        system = self._system_message(user_text)
        messages = [{"role": "system", "content": system}]
        messages.extend(self.history[-12:])
        messages.append({"role": "user", "content": user_text})

        result = self.client.chat(messages)
        assistant = (result.get("content") or "").strip()

        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": assistant})

        if self.memory:
            self.memory.add_message("user", user_text)
            self.memory.add_message("assistant", assistant)
            keys = ("좋아", "싫어", "나는", "제 이름", "내 이름")
            if len(user_text) <= 120 and any(k in user_text for k in keys):
                self.memory.add_memory(user_text, kind="fact", importance=0.7)

        if self.relationship and any(k in user_text for k in ("고마워", "감사", "좋아")):
            self.relationship.apply(2, 1, reason="positive_user_signal", mood="warm")

        return assistant
