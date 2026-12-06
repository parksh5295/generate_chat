"""OpenRouter OpenAI-compatible chat client (free models, no CN family)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

# 프로젝트 정책: 중국계 / 중국 기반 파인튜닝 계열 제외
_BLOCKED_SUBSTR = (
    "qwen",
    "deepseek",
    "glm",
    "chatglm",
    "yi-",
    "/yi/",
    "01-ai",
    "moonshot",
    "kimi",
    "baichuan",
    "internlm",
    "stepfun",
    "minimax",
)


def assert_model_allowed(model: str) -> None:
    m = (model or "").lower()
    for bad in _BLOCKED_SUBSTR:
        if bad in m:
            raise ValueError(
                f"모델 '{model}' 은 제외 정책(중국계 계열)에 해당합니다. "
                "Gemma / Llama / Ministral / GPT-OSS / Nemotron / Gemini 계열을 쓰세요."
            )


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        model: str = "google/gemma-2-9b-it:free",
        *,
        timeout: int = 180,
        base_url: str = "https://openrouter.ai/api/v1",
        site_url: str = "https://localhost",
        site_name: str = "generate_chat",
    ) -> None:
        if not api_key:
            raise ValueError(
                "OPENROUTER_API_KEY가 없습니다. https://openrouter.ai/keys 에서 발급 후 .env에 넣으세요."
            )
        assert_model_allowed(model)
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.base_url = base_url.rstrip("/")
        self.site_url = site_url
        self.site_name = site_name

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        top_p: float = 0.9,
        **kwargs: Any,
    ) -> dict[str, Any]:
        assert_model_allowed(self.model)
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "HTTP-Referer": self.site_url,
                "X-Title": self.site_name,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"OpenRouter HTTP {e.code}: {err}") from e

        choices = data.get("choices") or []
        content = ""
        if choices:
            content = ((choices[0].get("message") or {}).get("content")) or ""
        usage = data.get("usage") or {}
        return {
            "content": (content or "").strip(),
            "tokens_per_sec": None,
            "eval_count": usage.get("completion_tokens"),
            "raw": data,
            "provider": "openrouter",
            "model": self.model,
        }
