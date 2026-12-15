# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "numpy"]
# ///
"""ab_test.py - paired permutation test (sign flips), H0 and one conclusion.

Pairs rows of A and B by id (text|noise|level|seed). 10,000 random sign flips, seed 0.
One-sided by default (H0: B is not better than A); --two-sided for "is there any difference".

uv run ab_test.py results/A.csv results/B.csv --title "Test 1: translator prompt" \
    --change "one-line prompt -> role+task+format+checklist" --out results/ab.md [--append]
"""
import argparse

import numpy as np
import pandas as pd


def perm_test(diff, n=10_000, seed=0, two_sided=False):
    rng = np.random.default_rng(seed)
    obs = diff.mean()
    signs = rng.choice([-1, 1], size=(n, len(diff)))
    null = (signs * diff).mean(axis=1)
    if two_sided:
        return obs, float((np.abs(null) >= abs(obs) - 1e-12).mean())
    return obs, float((null >= obs - 1e-12).mean())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--title", default="A/B test")
    p.add_argument("--change", default="")
    p.add_argument("--metrics", default="judge_score,cosine_sim")
    p.add_argument("--two-sided", action="store_true")
    p.add_argument("--out", default="results/ab.md")
    p.add_argument("--append", action="store_true")
    a = p.parse_args()
    A, B = pd.read_csv(a.a), pd.read_csv(a.b)
    m = A.merge(B, on="id", suffixes=("_a", "_b"))
    h0 = ("version B is not different from version A" if a.two_sided
          else "version B is not better than version A")
    lines = [f"## {a.title}\n", f"- A = `{a.a}`, B = `{a.b}`",
             f"- change: {a.change}" if a.change else "",
             f"- **H0: {h0}** ({'two' if a.two_sided else 'one'}-sided paired permutation test, "
             "10,000 sign flips, seed 0)",
             f"- pairs: {len(m)} (same texts, noise conditions and seeds)\n",
             "| metric | mean A | mean B | diff (B−A) | p | effect size (d) |", "|---|---|---|---|---|---|"]
    verdicts = []
    for met in a.metrics.split(","):
        d = (m[f"{met}_b"] - m[f"{met}_a"]).dropna().to_numpy(dtype=float)
        obs, pv = perm_test(d, two_sided=a.two_sided)
        sd = d.std(ddof=1)
        eff = obs / sd if sd > 0 else float("nan")
        lines.append(f"| {met} | {m[f'{met}_a'].mean():.3f} | {m[f'{met}_b'].mean():.3f} | "
                     f"{obs:+.3f} | {pv:.4f} | {eff:.2f} |")
        verdicts.append((met, pv, obs))
    lines.append("")
    parts = []
    for met, pv, obs in verdicts:
        if pv < 0.05:
            parts.append(f"on {met} we reject H0 (p = {pv:.3f}, diff {obs:+.3f})")
        else:
            parts.append(f"on {met} we cannot reject H0 (p = {pv:.3f}): no proven difference")
    lines.append("**Conclusion:** " + "; ".join(parts) + ".\n")
    text = "\n".join(x for x in lines if x is not None)
    mode = "a" if a.append else "w"
    with open(a.out, mode, encoding="utf-8") as f:
        if not a.append:
            f.write("# A/B tests\n\n")
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
