"""Google AI Studio (Gemini) generateContent client."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


def _to_gemini_contents(
    messages: list[dict[str, str]],
) -> tuple[str | None, list[dict[str, Any]]]:
    """Split system text; map user/assistant → Gemini user/model turns."""
    system_parts: list[str] = []
    contents: list[dict[str, Any]] = []
    for msg in messages:
        role = (msg.get("role") or "user").lower()
        text = msg.get("content") or ""
        if role == "system":
            if text.strip():
                system_parts.append(text.strip())
            continue
        g_role = "model" if role == "assistant" else "user"
        # Merge consecutive same-role turns (Gemini prefers alternation)
        if contents and contents[-1]["role"] == g_role:
            contents[-1]["parts"][0]["text"] += "\n\n" + text
        else:
            contents.append({"role": g_role, "parts": [{"text": text}]})
    system = "\n\n".join(system_parts) if system_parts else None
    if not contents:
        contents = [{"role": "user", "parts": [{"text": ""}]}]
    return system, contents


class GeminiClient:
    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-flash-lite",
        *,
        timeout: int = 180,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
    ) -> None:
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY가 없습니다. Google AI Studio에서 키를 발급해 .env에 넣으세요."
            )
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.base_url = base_url.rstrip("/")

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        top_p: float = 0.9,
        **kwargs: Any,
    ) -> dict[str, Any]:
        system, contents = _to_gemini_contents(messages)
        body: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "topP": top_p,
            },
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}

        url = f"{self.base_url}/models/{self.model}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Gemini HTTP {e.code}: {err}") from e

        content = ""
        for cand in data.get("candidates") or []:
            for part in ((cand.get("content") or {}).get("parts") or []):
                if "text" in part:
                    content += part["text"]
        usage = data.get("usageMetadata") or {}
        return {
            "content": content.strip(),
            "tokens_per_sec": None,
            "eval_count": usage.get("candidatesTokenCount"),
            "raw": data,
            "provider": "gemini",
            "model": self.model,
        }
