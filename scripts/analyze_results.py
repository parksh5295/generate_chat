import json
from pathlib import Path
p = Path(r"c:\generate_chat\results\character_test_20261205T070839Z.json")
d = json.loads(p.read_text(encoding="utf-8"))
print("n_results", len(d["results"]))
for r in d["results"]:
    print("\n####", r["model"], "run", r["run"])
    ps = r.get("ps_after_load") or {}
    models = (ps.get("models") or [])
    if models:
        m0 = models[0]
        print("processor", m0.get("details",{}).get("parent_model"), "size", m0.get("size"), "proc", m0)
    for t in r["tests"]:
        print("\n==", t["test"])
        tps = [x["tokens_per_sec"] for x in t["turns"] if x.get("tokens_per_sec")]
        el = [x["elapsed_sec"] for x in t["turns"] if x.get("elapsed_sec")]
        print("avg_tps", round(sum(tps)/len(tps),2) if tps else None, "avg_sec", round(sum(el)/len(el),1) if el else None)
        for x in t["turns"]:
            a = (x.get("assistant") or "").replace("\n", " / ")
            print("--", x["turn"], "tps=", x.get("tokens_per_sec"))
            print(a[:500])