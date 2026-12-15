# /// script
# requires-python = ">=3.10"
# dependencies = ["pandas", "matplotlib"]
# ///
"""plot.py - quality vs noise. Two panels (char, word), mean +- sd over texts and seeds.

uv run plot.py results/A.csv results/noise-A.png
"""
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

METRICS = [("cosine_sim", "cosine"), ("levenshtein_sim", "levenshtein"), ("judge01", "judge / 5")]


def main():
    src, dst = sys.argv[1], sys.argv[2]
    df = pd.read_csv(src)
    df["judge01"] = df["judge_score"] / 5
    base = df[df.noise == "none"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    summary = []
    for ax, kind in zip(axes, ["char", "word"]):
        part = pd.concat([base.assign(noise=kind), df[df.noise == kind]])
        g = part.groupby("level")
        for col, label in METRICS:
            m, s = g[col].mean(), g[col].std().fillna(0)
            x = m.index * 100
            ax.errorbar(x, m.values, yerr=s.values, marker="o", capsize=3, label=label)
            for lv in m.index:
                summary.append((kind, lv, label, m[lv], s[lv]))
        ax.set_title(f"{kind} noise")
        ax.set_xlabel("noise level (%)")
        ax.set_ylim(0, 1.05)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("score (0-1)")
    axes[1].legend(loc="lower left")
    sizes = df.groupby(["noise", "level"]).size()
    n = f"{sizes.min()}-{sizes.max()}"
    fig.suptitle(f"Translation loop quality vs input noise · {src} · mean ± sd, n={n} per point")
    fig.tight_layout()
    fig.savefig(dst, dpi=140)
    print(f"saved {dst}")
    print(pd.DataFrame(summary, columns=["noise", "level", "metric", "mean", "sd"])
          .pivot_table(index=["noise", "level"], columns="metric", values="mean").round(3))


if __name__ == "__main__":
    main()
