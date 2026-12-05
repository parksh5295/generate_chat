"""CPU speed bench for Ollama models (Iris Xe / no CUDA)."""
from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HOST = "http://127.0.0.1:11434"
OUT = Path(__file__).resolve().parents[1] / "results" / "cpu_bench.json"
PROMPT = "오늘 정말 피곤해... 세리아답게 짧게 대답해줘."


def chat(model: str, num_ctx: int = 2048) -> dict:
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are Seria. Reply in Korean, stay in character, keep it short.",
            },
            {"role": "user", "content": PROMPT},
        ],
        "stream": False,
        "options": {
            "num_ctx": num_ctx,
            "temperature": 0.8,
            "top_p": 0.9,
            "repeat_penalty": 1.1,
        },
    }
    req = urllib.request.Request(
        f"{HOST}/api/chat",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    wall = time.perf_counter() - t0
    eval_count = data.get("eval_count") or 0
    eval_ns = data.get("eval_duration") or 0
    tps = (eval_count / (eval_ns / 1e9)) if eval_ns else None
    return {
        "model": model,
        "num_ctx": num_ctx,
        "wall_sec": round(wall, 3),
        "eval_count": eval_count,
        "tokens_per_sec": round(tps, 3) if tps else None,
        "load_ms": round((data.get("load_duration") or 0) / 1e6, 1),
        "content": (data.get("message") or {}).get("content", ""),
    }


def ps() -> dict:
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{HOST}/api/ps"), timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"error": str(exc)}


def main() -> None:
    models = ["rp-gemma1b", "rp-gemma"]
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "hardware": "i5-1235U / Iris Xe / RAM ~32GB / CPU-only",
        "results": [],
    }
    for model in models:
        print(f"bench {model} ...", flush=True)
        try:
            row = chat(model)
            row["ps"] = ps()
            report["results"].append(row)
            print(json.dumps({k: row[k] for k in ("model", "wall_sec", "tokens_per_sec", "load_ms")}, ensure_ascii=False), flush=True)
        except Exception as exc:
            report["results"].append({"model": model, "error": str(exc)})
            print(f"ERROR {model}: {exc}", flush=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {OUT}", flush=True)


if __name__ == "__main__":
    main()