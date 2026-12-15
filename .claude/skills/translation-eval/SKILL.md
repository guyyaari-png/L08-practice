---
name: translation-eval
description: Run and analyse the L08 translation-loop eval (EN->FR->HE->EN, Hebrew texts HE->EN->FR->HE) with controlled noise, an independent judge agent, blind human labels, confusion matrices, a cosine threshold sweep and paired A/B permutation tests. Use when the user says /translation-eval, asks to run the translation loop / eval experiment, re-run a version, label, analyse, run an A/B test, or update evals.md in the L08 project.
argument-hint: "[setup | pilot | run <V> | label | analyze | ab | report | all]"
---

# translation-eval · the L08 evals experiment

The experiment from lesson 8: the text goes around a translation loop, noise is injected
before the first translator, and an independent judge measures how much meaning survived.
**10% build, 90% check.** **The writer never checks itself.** **A number without a comparison proves nothing.**

All scripts live in `${CLAUDE_SKILL_DIR}/scripts/` (below: `S=${CLAUDE_SKILL_DIR}/scripts`).
Run everything from the project root (the folder with `texts/`, `versions/`, `results/`).
Run python with `uv run` (dependencies are inline). Read and write all files as UTF-8.

## Project layout the skill expects

```
texts/t*.txt                         test set (>= 6, at least one Hebrew)
versions/<V>/translator-fr|he|en.md  translator system prompts per version (A, B, ...)
versions/judge.md                    judge rubric (shared by all versions)
.claude/agents/                      the same agents for interactive use (/agents)
runs/log-<V>.jsonl                   every intermediate text of every loop (system log)
results/<V>.csv                      one row per loop
```

The three translators: `translator-fr` EN->FR, `translator-he` FR->HE, `translator-en` HE->EN.
English texts use fr -> he -> en; Hebrew texts use en -> fr -> he. Same three agents, different order.

## Phases (the argument picks one; `all` = in order, stopping for the human)

### setup: check the tools
1. `uv run $S/judge_tools.py --selftest` must give about ORIG vs R1: lev 0.73, cos 0.98;
   ORIG vs R3: lev 0.76, cos 0.68 (±0.02). Levenshtein favours the wrong R3, cosine does not.
2. `uv run $S/noise.py texts/t4.txt --type char --level 0.2 --seed 42` twice → identical output.

### pilot: measure cost before spending it
`uv run $S/run_loop.py --version A --out pilot --only t1 --seeds 42`
(11 loops = 44 calls). Report $/loop and s/loop, multiply by the full grid
(texts × 11 conditions × 3 seeds), and **tell the user the estimate before the full run**.

### run <V>: the full grid
`uv run $S/run_loop.py --version <V>` → conditions none + char/word 0.1..0.5 (11), seeds 42,43,44.
Run it in the background (it takes a while). It resumes if interrupted: just run it again.
Failed loops go to `runs/failed-<V>.jsonl` (mostly a safety-filter false positive on heavy word noise).
When the run ends, rename that file to `failed-<V>-attempt1.jsonl` and run again once to retry them;
keep what still fails as `failed-<V>-final.jsonl` and report it in evals.md (survivorship bias).
Each step is a fresh tool-less `claude -p` (haiku); the judge is `claude -p` (sonnet)
and never sees the middle steps. Then: `uv run $S/plot.py results/<V>.csv results/noise-<V>.png`.

### label: blind human labels (THE HUMAN DOES THIS, NEVER CLAUDE)
1. `uv run $S/human.py sheet results/A.csv runs/log-A.jsonl --n 40` → `results/human_a.csv`, `human_b.csv`
   (same 40 rows, stratified over all noise levels, no scores inside, different order per rater).
2. Start the blind labelling page in the background and open it in the browser pane:
   `uv run $S/label_server.py results/human_a.csv --port 8765` → http://localhost:8765
   (Yes/No buttons or y/n keys, every click saved at once, "back" to fix). Second rater: `human_b.csv`.
   Terminal fallback: `uv run $S/human.py label results/human_a.csv` (keystrokes may not reach
   the app's Terminal panel; the page is more reliable).
3. **Claude must never fill `human_kept`, never click the buttons, never suggest labels, and never show
   scores before labelling.** Explain the task in plain words (same facts? names, numbers, negations,
   nonsense words?) if the user is unsure.
4. When the user says "done", **verify the file**: count yes/no, and check the no-noise rows. All-same
   labels (e.g. 40 × "no" including near-identical pairs) are not a valid labelling; keep a copy in
   `runs/`, explain, and ask before resetting. If only one person is available, say so in evals.md.

### analyze: judging the judges
`uv run $S/evaluate_judges.py --results results/A.csv --human results/human_a.csv results/human_b.csv [--extra results/A-judge-haiku.csv]`
→ `results/confusion.md`, `confusion.png`, `threshold.png`: human agreement (% and kappa),
confusion matrices (TP/FP/FN/TN, accuracy, precision, recall) for the judge agent and cosine ≥ 0.85,
and a cosine threshold sweep 0.60–0.95 with a recommended threshold (cost = 2×FP + FN by default:
a broken translation that passes is worse; change `--fp-cost` if the user argues otherwise).

### ab: A/B tests, one change at a time
- Test 1 (translator prompt): run B (`run B`), then
  `uv run $S/ab_test.py results/A.csv results/B.csv --title "Test 1: translator prompt" --change "..." --out results/ab.md`
- Test 2 (judge model, only the judge changes): `uv run $S/rejudge.py runs/log-A.jsonl --model haiku --out results/A-judge-haiku.csv`, then
  `uv run $S/ab_test.py results/A.csv results/A-judge-haiku.csv --two-sided --metrics judge_score --title "Test 2: judge sonnet vs haiku" --out results/ab.md --append`
  and add `--extra results/A-judge-haiku.csv` to `analyze` to see which judge agrees more with the humans.
Write conclusions carefully: p > 0.05 means "no proven difference", never "B is worse".

### report: evals.md
Update `evals.md` (max ~1 page + tables): setup, results tables, links to every png/md,
one sentence per metric on when it lies, the chosen threshold and why, both A/B tests (H0, p, effect size),
the 10/90 audit from the CSVs (translator cost = `translate_cost_usd` vs testing cost = judge + B + rejudge + pilot),
limits, and next steps. Numbers must come from the files, never from memory.
