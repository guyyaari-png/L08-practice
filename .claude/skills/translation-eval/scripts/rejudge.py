# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""rejudge.py - re-judge the SAME finals with another judge model (A/B test on the judge).

Only the judge changes: same originals, same finals, same metrics, same rubric.
uv run rejudge.py runs/log-A.jsonl --model haiku --out results/A-judge-haiku.csv
"""
import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from claude_call import call, first_json  # noqa: E402

COLS = ["id", "text", "lang", "noise", "level", "seed", "cosine_sim", "levenshtein_sim",
        "judge_score", "meaning_preserved", "judge_cost_usd", "judge_reason"]


def judge(prompt, model, d):
    msg = (f"ORIGINAL:\n{d['original']}\n\nFINAL:\n{d['final']}\n\nMETRICS (judge_tools.py): "
           + json.dumps({"cosine_sim": d["cosine_sim"], "levenshtein_sim": d["levenshtein_sim"]}))
    v, cost = {}, 0.0
    for _ in range(3):
        j = call(prompt, msg, model)
        cost += j["cost_usd"]
        try:
            v = first_json(j["text"])
            break
        except (ValueError, json.JSONDecodeError):
            continue
    row = {k: d[k] for k in COLS[:8]}
    row.update(judge_score=v.get("score"), meaning_preserved=v.get("meaning_preserved"),
               judge_cost_usd=round(cost, 6), judge_reason=v.get("reason", ""))
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("log")
    p.add_argument("--model", default="haiku")
    p.add_argument("--prompt", default="versions/judge.md")
    p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    prompt = Path(a.prompt).read_text(encoding="utf-8").strip()
    logs = {}
    for line in open(a.log, encoding="utf-8"):
        d = json.loads(line)
        logs[d["id"]] = d
    out = Path(a.out)
    done = set()
    if out.exists():
        done = {r["id"] for r in csv.DictReader(out.open(encoding="utf-8"))}
    todo = [d for k, d in logs.items() if k not in done]
    print(f"{len(done)} done, {len(todo)} to judge with {a.model}", flush=True)
    new = not out.exists()
    with out.open("a", newline="", encoding="utf-8") as f, ThreadPoolExecutor(a.workers) as ex:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new:
            w.writeheader()
        for i, row in enumerate(ex.map(lambda d: judge(prompt, a.model, d), todo), 1):
            w.writerow(row)
            f.flush()
            if i % 20 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
