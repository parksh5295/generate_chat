"""Create LLM clients by provider name. Keys from env / .env only."""
from __future__ import annotations

from typing import Any

from src.llm.env_config import get_env, load_dotenv
from src.llm.gemini_client import GeminiClient
# from src.llm.ollama_client import OllamaClient  # removed: Ollama local provider disabled
from src.llm.openrouter_client import OpenRouterClient

# 기본: 클라우드 Gemini (로컬 GPU 불필요). 모델 ID는 AI Studio에서 확인·변경.
DEFAULT_PROVIDER = "gemini"
DEFAULT_MODELS = {
    "gemini": "gemini-3.5-flash-lite",
    "openrouter": "google/gemma-2-9b-it:free",
    # "ollama": "rp-gemma",  # disabled
}


def create_client(
    provider: str | None = None,
    model: str | None = None,
    **kwargs: Any,
) -> Any:
    load_dotenv()
    name = (provider or get_env("LLM_PROVIDER") or DEFAULT_PROVIDER).strip().lower()
    model_name = (model or "").strip() or get_env(
        "LLM_MODEL",
        default=DEFAULT_MODELS.get(name, ""),
    )

    if name in {"gemini", "google"}:
        key = get_env("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_AI_STUDIO_API_KEY")
        return GeminiClient(
            api_key=key,
            model=model_name or DEFAULT_MODELS["gemini"],
            timeout=int(kwargs.get("timeout") or 180),
        )

    if name in {"openrouter", "or"}:
        key = get_env("OPENROUTER_API_KEY")
        return OpenRouterClient(
            api_key=key,
            model=model_name or DEFAULT_MODELS["openrouter"],
            timeout=int(kwargs.get("timeout") or 180),
        )

    # if name in {"ollama", "local"}:  # disabled — local Ollama provider removed
    #     return OllamaClient(
    #         model=model_name or DEFAULT_MODELS["ollama"],
    #         host=get_env("OLLAMA_HOST", default="http://127.0.0.1:11434"),
    #         timeout=int(kwargs.get("timeout") or 600),
    #     )

    raise ValueError(
        f"알 수 없는 provider: {name}. 사용: gemini | openrouter"
    )


class ProviderManager:
    """Hold one active client; swap provider without touching session/memory code."""

    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
        **kwargs: Any,
    ) -> None:
        self._kwargs = kwargs
        self.provider = (provider or DEFAULT_PROVIDER).strip().lower()
        self.client = create_client(self.provider, model, **kwargs)

    @property
    def model(self) -> str:
        return getattr(self.client, "model", "")

    def use(self, provider: str, model: str | None = None) -> None:
        self.provider = provider.strip().lower()
        self.client = create_client(self.provider, model, **self._kwargs)

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> dict[str, Any]:
        return self.client.chat(messages, **kwargs)
