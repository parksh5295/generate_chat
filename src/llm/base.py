"""Common LLM chat interface."""
from __future__ import annotations

from typing import Any, Protocol


class LLMClient(Protocol):
    """Minimal chat client used by ChatSession."""

    model: str

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        top_p: float = 0.9,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Return dict with at least ``content`` (str)."""
        ...
