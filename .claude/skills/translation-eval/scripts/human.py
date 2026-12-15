"""human.py - blind human labelling. No scores are ever shown.

uv run human.py sheet results/A.csv runs/log-A.jsonl --n 40
    -> results/human_a.csv and results/human_b.csv (same rows, order shuffled per rater)
uv run human.py label results/human_a.csv
    -> shows ORIGINAL vs FINAL, you answer y / n (meaning kept?), saved after every answer.
       q = quit (resume later).
"""
import argparse
import csv
import json
import random
import textwrap
from pathlib import Path

FIELDS = ["id", "original", "final", "human_kept"]


def sheet(a):
    rows = list(csv.DictReader(open(a.results, encoding="utf-8")))
    logs = {}
    for line in open(a.log, encoding="utf-8"):
        d = json.loads(line)
        logs[d["id"]] = d
    rng = random.Random(1)
    # stratify: take from every noise level so that broken outputs exist
    by_level = {}
    for r in rows:
        by_level.setdefault((r["noise"], r["level"]), []).append(r)
    picked, pools = [], [rng.sample(v, len(v)) for _, v in sorted(by_level.items())]
    while len(picked) < a.n and any(pools):
        for pool in pools:
            if pool and len(picked) < a.n:
                picked.append(pool.pop())
    out = Path(a.results).parent
    for rater, seed in (("a", 11), ("b", 12)):
        order = picked[:]
        random.Random(seed).shuffle(order)
        with open(out / f"human_{rater}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            for r in order:
                d = logs[r["id"]]
                w.writerow({"id": r["id"], "original": d["original"], "final": d["final"],
                            "human_kept": ""})
    print(f"wrote {out}/human_a.csv and human_b.csv with {len(picked)} rows (no scores inside)")


def label(a):
    path = Path(a.file)
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    todo = [r for r in rows if r["human_kept"] not in ("yes", "no")]
    print(f"{len(rows) - len(todo)}/{len(rows)} already labelled. "
          "Question: was the MEANING of the original kept? (ignore style)\n")
    for i, r in enumerate(todo, 1):
        print("=" * 78)
        print(f"[{len(rows) - len(todo) + i}/{len(rows)}]")
        print("ORIGINAL:\n" + textwrap.fill(r["original"], 78))
        print("\nFINAL:\n" + textwrap.fill(r["final"], 78))
        ans = ""
        while ans not in ("y", "n", "q"):
            ans = input("\nmeaning kept? [y/n/q] ").strip().lower()
        if ans == "q":
            break
        r["human_kept"] = "yes" if ans == "y" else "no"
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    done = sum(r["human_kept"] in ("yes", "no") for r in rows)
    print(f"\nsaved {path}: {done}/{len(rows)} labelled")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet")
    s.add_argument("results")
    s.add_argument("log")
    s.add_argument("--n", type=int, default=40)
    lb = sub.add_parser("label")
    lb.add_argument("file")
    a = p.parse_args()
    sheet(a) if a.cmd == "sheet" else label(a)


if __name__ == "__main__":
    main()
