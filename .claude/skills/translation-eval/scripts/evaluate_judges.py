# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "matplotlib", "numpy", "tabulate"]
# ///
"""evaluate_judges.py - judging the judges against the human labels.

  agreement   human_a vs human_b: % agreement + Cohen's kappa
  confusion   confusion matrices of every judge vs the human label  -> confusion.md/.png
  threshold   sweep cosine thresholds 0.60..0.95: FP vs FN           -> threshold.png

Positive = meaning kept. Human label = human_a (or both raters when they agree, --consensus).

uv run evaluate_judges.py --results results/A.csv --human results/human_a.csv results/human_b.csv \
    [--extra results/A-judge-haiku.csv] [--fp-cost 2] [--threshold 0.85]
"""
import argparse
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def as_bool(s):
    return s.astype(str).str.lower().isin(["true", "yes", "1"])


def cm(pred, truth):
    tp, fp = int((pred & truth).sum()), int((pred & ~truth).sum())
    fn, tn = int((~pred & truth).sum()), int((~pred & ~truth).sum())
    n = tp + fp + fn + tn
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "acc": (tp + tn) / n if n else np.nan,
            "prec": tp / (tp + fp) if tp + fp else np.nan, "rec": tp / (tp + fn) if tp + fn else np.nan}


def agreement(h):
    a, b = h["kept_a"], h["kept_b"]
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    kappa = (po - pe) / (1 - pe) if pe < 1 else np.nan
    return po, kappa, int((a != b).sum())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--results", required=True)
    p.add_argument("--human", nargs="+", required=True)
    p.add_argument("--extra", nargs="*", default=[], help="other judge runs on the same loops")
    p.add_argument("--threshold", type=float, default=0.85)
    p.add_argument("--fp-cost", type=float, default=2.0, help="how much worse is FP than FN")
    a = p.parse_args()
    out = Path(a.results).parent
    res = pd.read_csv(a.results)
    hs = [pd.read_csv(f)[["id", "human_kept"]] for f in a.human]
    h = hs[0].rename(columns={"human_kept": "lab_a"})
    h = h[h.lab_a.isin(["yes", "no"])]
    h["kept_a"] = h.lab_a == "yes"
    if h.empty:
        raise SystemExit(f"no human labels in {a.human[0]} - run: uv run human.py label {a.human[0]}")
    md = [f"# Judging the judges · {a.results}\n", "Positive = meaning kept. "
          "Human label = rater A (blind; no scores shown while labelling).\n"]
    if len(hs) > 1:
        hb = hs[1].rename(columns={"human_kept": "lab_b"})
        h = h.merge(hb[hb.lab_b.isin(["yes", "no"])], on="id", how="left")
        both = h.dropna(subset=["lab_b"]).copy()
        both["kept_b"] = both.lab_b == "yes"
        if len(both):
            po, k, dis = agreement(both)
            md.append(f"## Human agreement\n\nrater A vs rater B on {len(both)} rows: "
                      f"**{po:.0%} agreement**, Cohen's kappa = {k:.2f}, {dis} disagreements.\n")
    df = h.merge(res, on="id")
    truth = df.kept_a.to_numpy()
    judges = {"judge agent (sonnet)": as_bool(df.meaning_preserved).to_numpy(),
              f"cosine >= {a.threshold}": (df.cosine_sim >= a.threshold).to_numpy()}
    for f in a.extra:
        e = pd.read_csv(f)[["id", "meaning_preserved"]].rename(columns={"meaning_preserved": "mp"})
        d2 = df[["id"]].merge(e, on="id", how="left")
        judges[f"judge {Path(f).stem}"] = as_bool(d2.mp).to_numpy()
    table = pd.DataFrame({k: cm(v, truth) for k, v in judges.items()}).T
    table = table.astype({c: int for c in ["TP", "FP", "FN", "TN"]})
    md.append(f"## Confusion matrices (n = {len(df)} human labels)\n")
    md.append(table.to_markdown(floatfmt=("", ".0f", ".0f", ".0f", ".0f", ".2f", ".2f", ".2f")) + "\n")
    fp_rows = df[judges[f"cosine >= {a.threshold}"] & ~truth]
    md.append(f"cosine >= {a.threshold} passed **{len(fp_rows)}** outputs the human called broken "
              "(false positives). Examples:\n")
    for _, r in fp_rows.head(3).iterrows():
        md.append(f"- `{r.id}` cosine {r.cosine_sim:.2f}, judge {r.judge_score}: {r.judge_reason}")
    # threshold sweep
    ths = np.round(np.arange(0.60, 0.951, 0.01), 2)
    sweep = pd.DataFrame([{**cm((df.cosine_sim >= t).to_numpy(), truth), "t": t} for t in ths])
    sweep["cost"] = a.fp_cost * sweep.FP + sweep.FN
    best = sweep.loc[sweep.cost.idxmin()]
    md.append(f"\n## Cosine threshold sweep 0.60–0.95\n\nCost = {a.fp_cost:g}×FP + FN "
              "(a broken translation that passes is worse than a good one sent back for review). "
              f"**Recommended threshold: {best.t:.2f}** (FP {best.FP:.0f}, FN {best.FN:.0f}, "
              f"accuracy {best.acc:.2f}).\n")
    md.append(sweep[sweep.t.isin(np.round(np.arange(0.60, 0.951, 0.05), 2))]
              [["t", "TP", "FP", "FN", "TN", "acc", "prec", "rec"]].to_markdown(
                  index=False, floatfmt=(".2f", ".0f", ".0f", ".0f", ".0f", ".2f", ".2f", ".2f")))
    # figures
    fig, axes = plt.subplots(1, len(judges), figsize=(4 * len(judges), 3.6))
    for ax, (name, pred) in zip(np.atleast_1d(axes), judges.items()):
        c = cm(pred, truth)
        m = np.array([[c["TP"], c["FN"]], [c["FP"], c["TN"]]])
        ax.imshow(m, cmap="Blues")
        for (i, j), v in np.ndenumerate(m):
            ax.text(j, i, v, ha="center", va="center", fontsize=14)
        ax.set_xticks([0, 1], ["judge: kept", "judge: broken"])
        ax.set_yticks([0, 1], ["human: kept", "human: broken"])
        ax.set_title(f"{name}\nacc {c['acc']:.2f}", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "confusion.png", dpi=140)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(sweep.t, sweep.FP, marker=".", label="FP: broken but passed")
    ax.plot(sweep.t, sweep.FN, marker=".", label="FN: good but rejected")
    ax.axvline(best.t, color="gray", ls="--", label=f"chosen {best.t:.2f}")
    ax.set_xlabel("cosine threshold")
    ax.set_ylabel("count")
    ax.set_title(f"Cosine threshold vs human labels (n={len(df)})")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "threshold.png", dpi=140)
    (out / "confusion.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nsaved {out}/confusion.md, confusion.png, threshold.png")


if __name__ == "__main__":
    main()
