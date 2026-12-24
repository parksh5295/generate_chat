"""LLM providers: Gemini / OpenRouter behind one interface."""
# Ollama provider removed (comment only) — see provider_manager.py.
from __future__ import annotations

from src.llm.provider_manager import ProviderManager, create_client

__all__ = ["ProviderManager", "create_client"]
