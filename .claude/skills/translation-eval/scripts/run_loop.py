# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""run_loop.py - the manager agent: runs the whole translation-loop experiment.

English text: EN -> FR -> HE -> EN (translator-fr, translator-he, translator-en)
Hebrew text:  HE -> EN -> FR -> HE (translator-en, translator-fr, translator-he)
Noise is injected by code, before the FIRST translator only.
Every step is a fresh `claude -p` call (clean context). Then an independent judge.

Resumes safely: loops already in results/<OUT>.csv are skipped.

uv run run_loop.py --version A                      # full grid
uv run run_loop.py --version A --only t1 --seeds 42 # pilot
"""
import argparse
import csv
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from claude_call import call, first_json  # noqa: E402
from judge_tools import metrics  # noqa: E402
from noise import apply_noise, is_hebrew  # noqa: E402

COLS = ["id", "text", "lang", "noise", "level", "seed", "cosine_sim", "levenshtein_sim",
        "judge_score", "meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented",
        "input_tokens", "output_tokens", "cost_usd", "translate_cost_usd", "judge_cost_usd",
        "seconds", "judge_reason"]
CHAIN = {"en": ["translator-fr", "translator-he", "translator-en"],
         "he": ["translator-en", "translator-fr", "translator-he"]}
LOCK = threading.Lock()


def grid(texts, levels, seeds):
    conds = [("none", 0.0)] + [(k, lv) for k in ("char", "word") for lv in levels]
    return [(t, k, lv, s) for t in texts for (k, lv) in conds for s in seeds]


def one_loop(root, prompts, judge_prompt, args, text_file, kind, level, seed):
    t0 = time.time()
    original = text_file.read_text(encoding="utf-8").strip()
    lang = "he" if is_hebrew(original) else "en"
    noisy = apply_noise(original, kind, level, seed)
    cur, steps, tin, tout, tcost = noisy, [], 0, 0, 0.0
    for agent in CHAIN[lang]:
        r = call(prompts[agent], cur, args.translator_model)
        steps.append({"agent": agent, "output": r["text"]})
        cur = r["text"]
        tin, tout, tcost = tin + r["input_tokens"], tout + r["output_tokens"], tcost + r["cost_usd"]
    final = cur
    with LOCK:  # the embedding model is shared between threads
        m = metrics(original, final)
    msg = (f"ORIGINAL:\n{original}\n\nFINAL:\n{final}\n\n"
           f"METRICS (judge_tools.py): {json.dumps(m)}")
    verdict = None
    for _ in range(3):
        j = call(judge_prompt, msg, args.judge_model)
        tin, tout = tin + j["input_tokens"], tout + j["output_tokens"]
        try:
            verdict = first_json(j["text"])
            break
        except (ValueError, json.JSONDecodeError):
            continue
    verdict = verdict or {}
    row = {
        "id": f"{text_file.stem}|{kind}|{level}|{seed}", "text": text_file.stem, "lang": lang,
        "noise": kind, "level": level, "seed": seed,
        "cosine_sim": m["cosine_sim"], "levenshtein_sim": m["levenshtein_sim"],
        "judge_score": verdict.get("score"), "meaning_preserved": verdict.get("meaning_preserved"),
        "names_ok": verdict.get("names_ok"), "numbers_ok": verdict.get("numbers_ok"),
        "negation_ok": verdict.get("negation_ok"), "invented": verdict.get("invented"),
        "input_tokens": tin, "output_tokens": tout,
        "cost_usd": round(tcost + j["cost_usd"], 6), "translate_cost_usd": round(tcost, 6),
        "judge_cost_usd": round(j["cost_usd"], 6), "seconds": round(time.time() - t0, 1),
        "judge_reason": verdict.get("reason", ""),
    }
    log = {**row, "original": original, "noisy": noisy, "steps": steps, "final": final,
           "judge_raw": j["text"], "version": args.version}
    return row, log


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--version", required=True, help="folder under versions/ (A, B, ...)")
    p.add_argument("--out", help="output name (default = version)")
    p.add_argument("--root", default=".")
    p.add_argument("--only", nargs="*", help="text stems, e.g. t1 t5")
    p.add_argument("--levels", default="0.1,0.2,0.3,0.4,0.5")
    p.add_argument("--seeds", default="42,43,44")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--translator-model", default="haiku")
    p.add_argument("--judge-model", default="sonnet")
    p.add_argument("--judge-prompt", default="versions/judge.md")
    args = p.parse_args()
    root, out = Path(args.root), args.out or args.version
    prompts = {a: (root / "versions" / args.version / f"{a}.md").read_text(encoding="utf-8").strip()
               for a in CHAIN["en"]}
    judge_prompt = (root / args.judge_prompt).read_text(encoding="utf-8").strip()
    texts = sorted((root / "texts").glob("t*.txt"))
    if args.only:
        texts = [t for t in texts if t.stem in args.only]
    jobs = grid(texts, [float(x) for x in args.levels.split(",")],
                [int(x) for x in args.seeds.split(",")])
    csv_path, log_path = root / "results" / f"{out}.csv", root / "runs" / f"log-{out}.jsonl"
    csv_path.parent.mkdir(exist_ok=True)
    log_path.parent.mkdir(exist_ok=True)
    done = set()
    if csv_path.exists():
        done = {r["id"] for r in csv.DictReader(csv_path.open(encoding="utf-8"))}
    jobs = [j for j in jobs if f"{j[0].stem}|{j[1]}|{j[2]}|{j[3]}" not in done]
    print(f"{len(done)} loops already done, {len(jobs)} to run", flush=True)
    metrics("warm up", "the model")  # load the embedding model once, before threads
    new = not csv_path.exists()
    t0, total_cost, n = time.time(), 0.0, 0
    with csv_path.open("a", newline="", encoding="utf-8") as fc, \
            log_path.open("a", encoding="utf-8") as fl, ThreadPoolExecutor(args.workers) as ex:
        w = csv.DictWriter(fc, fieldnames=COLS)
        if new:
            w.writeheader()
        futs = {ex.submit(one_loop, root, prompts, judge_prompt, args, *j): j for j in jobs}
        for f in as_completed(futs):
            try:
                row, log = f.result()
            except Exception as e:  # noqa: BLE001 - keep the rest of the run alive
                t, k, lv, s = futs[f]
                err = str(e).splitlines()[0][:200]
                print(f"  ! {t.stem}|{k}|{lv}|{s} failed: {err}", flush=True)
                with (root / "runs" / f"failed-{out}.jsonl").open("a", encoding="utf-8") as ff:
                    ff.write(json.dumps({"id": f"{t.stem}|{k}|{lv}|{s}", "error": err}) + "\n")
                continue
            n += 1
            total_cost += row["cost_usd"]
            w.writerow(row)
            fc.flush()
            fl.write(json.dumps(log, ensure_ascii=False) + "\n")
            fl.flush()
            ok = "✓" if row["meaning_preserved"] else "✗"
            print(f"[{n:>3}/{len(jobs)}] {row['id']:<22} cos {row['cosine_sim']:.2f} "
                  f"judge {row['judge_score']} {ok}  ${total_cost:.3f}", flush=True)
    print(f"saved {csv_path} · {log_path} · {n} loops · ${total_cost:.3f} · "
          f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
