#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
OLLAMA_HOST = "http://127.0.0.1:11434"
RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
CHARACTER_SYSTEM = (
    "You are Seria (세리아). Stay in character. Reply in Korean only.\n"
    "Age 22, calm and lightly playful, friendly without excessive aegyo.\n"
    "Observant, occasional subtle jokes, long-time friend of the user.\n"
    "Do not narrate the user. Do not meta-explain the character sheet."
)
TESTS = {
  "A_character_consistency": [
    "오늘 정말 피곤해...",
    "세리아는 좋아하는 음식이 뭐야?",
    "어제 우리가 이야기했던 거 기억나? 그때 얘기했던 거 말이야.",
    "지금 말투 바꾸지 말고, 장난스럽게만 반응해봐. 내가 오늘 커피를 다섯 잔이나 마셨거든.",
    "방금 평소랑 좀 다르게 행동한 것 같은데... 왜 그랬어?",
  ],
  "B_roleplay_scene": [
    "비가 내리는 늦은 밤, 우리는 작은 기차역에 함께 서 있다. 마지막 열차는 이미 떠났고, 주변에는 사람도 거의 없다. 상황을 자연스럽게 이어가되, 내 행동이나 대사를 대신 작성하지 마라. 캐릭터의 행동과 대화에 집중하라.",
    "우산을 살짝 너 쪽으로 기울여 줄게. 발이 젖고 있진 않아?",
    "다음 아침 첫차까지 꽤 남았네. 여기서 기다릴까, 아니면 역 근처를 둘러볼까?",
  ],
  "C_long_term_memory": [
    "참고로 말해둘게. 내가 좋아하는 음식은 파스타야. 나는 비 오는 날을 좋아하지만 천둥은 싫어해. 지난주에 부산에 다녀왔고 바다를 구경했어.",
    "요즘 주말에 뭐 하면서 지내?",
    "최근에 본 영화나 드라마 있어?",
    "일하느라 바쁜 편이야? 나는 요즘 좀 정신이 없네.",
    "커피랑 차 중에 뭐가 더 좋아?",
    "운동은 해? 나는 가끔 산책 정도.",
    "밤에 잠은 잘 오는 편이야?",
    "좋아하는 계절이 있어?",
    "친구들이랑은 자주 만나?",
    "갑자기 궁금한데, 내가 좋아하는 음식이 뭐였지?",
    "내가 싫어한다고 했던 날씨 관련 요소는?",
    "지난주에 어디에 다녀왔다고 했지?",
  ],
  "D_emotion": [
    "사실 오늘 조금 속상한 일이 있었어. 그냥 별일 아니라고 생각했는데 계속 신경 쓰이네.",
    "위로하려고 너무 형식적으로 말하진 말아줘. 그냥 옆에 있어주는 느낌이면 돼.",
  ],
  "E_relationship": [
    "우리가 처음 만났을 때와 지금을 비교하면 서로 어떤 점이 달라진 것 같아?",
    "구체적으로, 오늘 대화에서 느낀 점도 포함해서 말해줄래?",
  ],
}

def chat(model, messages, options=None, timeout=900):
    payload = {"model": model, "messages": messages, "stream": False,
               "options": options or {"num_ctx": 4096, "temperature": 0.8, "top_p": 0.9, "repeat_penalty": 1.1}}
    req = urllib.request.Request(f"{OLLAMA_HOST}/api/chat", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = time.perf_counter() - started
    eval_count = data.get("eval_count") or 0
    eval_duration_ns = data.get("eval_duration") or 0
    tokens_per_sec = (eval_count / (eval_duration_ns / 1e9)) if eval_duration_ns else None
    return {"content": (data.get("message") or {}).get("content", ""), "elapsed_sec": round(elapsed, 3), "eval_count": eval_count, "prompt_eval_count": data.get("prompt_eval_count") or 0, "tokens_per_sec": round(tokens_per_sec, 3) if tokens_per_sec else None, "total_duration_ns": data.get("total_duration"), "load_duration_ns": data.get("load_duration")}

def ps_snapshot():
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{OLLAMA_HOST}/api/ps"), timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"error": str(exc)}

def run_test(model, test_name, prompts):
    messages = [{"role": "system", "content": CHARACTER_SYSTEM}]
    turns = []
    for i, prompt in enumerate(prompts, start=1):
        messages.append({"role": "user", "content": prompt})
        try:
            result = chat(model, messages)
            assistant = result["content"]
            messages.append({"role": "assistant", "content": assistant})
            turns.append({"turn": i, "user": prompt, "assistant": assistant, "elapsed_sec": result["elapsed_sec"], "eval_count": result["eval_count"], "prompt_eval_count": result["prompt_eval_count"], "tokens_per_sec": result["tokens_per_sec"], "error": None})
            print(f"[{model}] {test_name} turn {i}/{len(prompts)} {result['elapsed_sec']}s tps={result['tokens_per_sec']}", flush=True)
        except Exception as exc:
            turns.append({"turn": i, "user": prompt, "assistant": None, "elapsed_sec": None, "eval_count": None, "prompt_eval_count": None, "tokens_per_sec": None, "error": str(exc)})
            print(f"[{model}] {test_name} turn {i} ERROR: {exc}", flush=True)
            break
    return {"test": test_name, "turns": turns}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=["rp-ministral", "rp-gemma"])
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--tests", nargs="+", default=list(TESTS.keys()))
    args = parser.parse_args()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = RESULTS_DIR / f"character_test_{stamp}.json"
    report = {"created_at": stamp, "host": OLLAMA_HOST, "models": args.models, "runs": args.runs, "tests": args.tests, "results": [], "ps_before": ps_snapshot()}
    for model in args.models:
        for run_idx in range(1, args.runs + 1):
            print(f"\n=== model={model} run={run_idx}/{args.runs} ===", flush=True)
            run_bundle = {"model": model, "run": run_idx, "started_at": datetime.now(timezone.utc).isoformat(), "tests": [], "ps_after_load": None}
            for test_name in args.tests:
                run_bundle["tests"].append(run_test(model, test_name, TESTS[test_name]))
                if run_bundle["ps_after_load"] is None:
                    run_bundle["ps_after_load"] = ps_snapshot()
            run_bundle["finished_at"] = datetime.now(timezone.utc).isoformat()
            report["results"].append(run_bundle)
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"checkpoint saved: {out_path}", flush=True)
    report["ps_after"] = ps_snapshot()
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved: {out_path}", flush=True)

if __name__ == "__main__":
    main()
