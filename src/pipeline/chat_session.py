"""Session-based chat pipeline: Character + World + Story + Session → LLM provider."""
from __future__ import annotations

from src.llm.provider_manager import ProviderManager
from src.memory_manager import MemoryManager
from src.relationship_manager import RelationshipManager
from src.pipeline.prompt_assembler import PromptAssembler
from src.pipeline.reaction_controller import ReactionController
from src.pipeline.response_format import (
    extract_narrative,
    format_story_reply,
    looks_like_format_echo,
)


class ChatSession:
    def __init__(
        self,
        session_id: str,
        *,
        provider: str = "gemini",
        model: str | None = None,
        use_memory: bool = True,
        save_memory: bool = False,
        use_world: bool = True,
        persist_world: bool = False,
        use_relationship: bool = True,
    ) -> None:
        self.session_id = session_id
        assembled = PromptAssembler().load_session(session_id)
        self.assembled = assembled
        self.dir = assembled.session_dir
        self.system_base = assembled.system_prompt
        self.reaction = assembled.reaction
        if self.reaction is None:
            raise ValueError(f"reaction config missing for session: {session_id}")
        self.controller = ReactionController(self.reaction)
        self.user_display_name = assembled.user_display_name or self.reaction.user_display_name

        data_dir = self.dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)

        self.world = assembled.state if use_world else None
        self.persist_world = persist_world
        self.memory = MemoryManager(data_dir / "memory.db") if use_memory else None
        self.save_memory = save_memory
        self.relationship = (
            RelationshipManager(data_dir / "relationship.db") if use_relationship else None
        )
        self.llm = ProviderManager(provider=provider, model=model)
        self.provider = self.llm.provider
        self.model = self.llm.model
        self.history: list[dict[str, str]] = []

    def _state_dict(self) -> dict:
        if not self.world:
            return {}
        return dict(self.world.state or {})

    def _format_state(self, user_text: str) -> dict:
        return self.controller.format_state(self._state_dict(), user_text)

    def _system_message(self, user_text: str) -> str:
        parts = [self.system_base]
        state = self._state_dict()
        if self.world:
            parts.append(self.world.as_prompt_block(self._format_state(user_text)))
        if self.relationship:
            parts.append(self.relationship.to_prompt_block())
        if self.memory:
            hits = self.memory.search(user_text, limit=5)
            if hits:
                mem_lines = ["- (" + h.kind + ") " + h.content for h in hits]
                parts.append("[memory]\n" + "\n".join(mem_lines))

        parts.append(self.controller.style_hard_block())

        transition_block = self.controller.transition_prompt_block(user_text)
        if transition_block:
            parts.append(transition_block)
        else:
            asleep_block = self.controller.asleep_prompt_block(state, user_text)
            if asleep_block:
                parts.append(asleep_block)
        return "\n\n".join(parts)

    def _tag_user(self, user_text: str) -> str:
        tips = self.controller.tag_user_tips(self._state_dict(), user_text)
        uname = self.user_display_name
        return f"[USER / {uname}]\n" + " ".join(tips) + "\n\n" + user_text

    def _generate(self, system: str, tagged_user: str, *, correction: str = "") -> str:
        messages = [{"role": "system", "content": system}]
        if not correction:
            messages.extend(self.history[-12:])
        content = tagged_user
        if correction:
            content = tagged_user + "\n\n[correction]\n" + correction
        messages.append({"role": "user", "content": content})
        result = self.llm.chat(messages)
        return (result.get("content") or "").strip()

    def ask(self, user_text: str) -> str:
        user_text = (user_text or "").strip()
        if not user_text:
            return ""

        if self.world and self.persist_world:
            self.world.reflect_user_action(user_text)

        system = self._system_message(user_text)
        tagged_user = self._tag_user(user_text)
        state = self._state_dict()

        assistant = self._generate(system, tagged_user)
        narrative = extract_narrative(assistant, self.reaction)
        if looks_like_format_echo(assistant) or self.controller.needs_retry(
            state, user_text, assistant, narrative=narrative
        ):
            assistant = self._generate(
                system,
                tagged_user,
                correction=self.controller.correction_text(),
            )
            if self.controller.speaker_mashup(assistant):
                assistant = self.controller.split_speaker_mashup(assistant)

        narrative = extract_narrative(assistant, self.reaction)
        if self.controller.speaker_mashup(narrative):
            narrative = self.controller.split_speaker_mashup(narrative)

        formatted = format_story_reply(
            narrative,
            state=self._format_state(user_text),
            reaction=self.reaction,
        )

        self.history.append({"role": "user", "content": tagged_user})
        self.history.append({"role": "assistant", "content": narrative or assistant})

        if self.memory and self.save_memory:
            self.memory.add_message("user", user_text)
            self.memory.add_message("assistant", formatted)
            keys = ("좋아", "싫어", "나는", "제 이름", "내 이름")
            if len(user_text) <= 120 and any(k in user_text for k in keys):
                self.memory.add_memory(user_text, kind="fact", importance=0.7)

        if self.relationship and any(k in user_text for k in ("고마워", "감사", "좋아")):
            self.relationship.apply(2, 1, reason="positive_user_signal", mood="warm")

        return formatted
