"""Ollama local client (optional fallback; not required for cloud MVP)."""
from __future__ import annotations

from typing import Any

from src.pipeline.ollama_client import OllamaClient as _PipelineOllama


class OllamaClient:
    """Thin adapter matching Gemini/OpenRouter return shape."""

    def __init__(
        self,
        model: str = "rp-gemma",
        *,
        host: str = "http://127.0.0.1:11434",
        timeout: int = 600,
    ) -> None:
        self.model = model
        self._inner = _PipelineOllama(host=host, model=model, timeout=timeout)

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        top_p: float = 0.9,
        **kwargs: Any,
    ) -> dict[str, Any]:
        result = self._inner.chat(
            messages,
            temperature=temperature,
            top_p=top_p,
            num_ctx=int(kwargs.get("num_ctx") or 8192),
            repeat_penalty=float(kwargs.get("repeat_penalty") or 1.1),
        )
        result["provider"] = "ollama"
        result["model"] = self.model
        return result
