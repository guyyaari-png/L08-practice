# A/B tests

## Test 1: translator prompt (A one-line vs B role+task+format+checklist)

- A = `results/A.csv`, B = `results/B.csv`
- change: translator system prompts only: one line -> ROLE + TASK (silent checklist of names, numbers, dates, negations) + FORMAT
- **H0: version B is not better than version A** (one-sided paired permutation test, 10,000 sign flips, seed 0)
- pairs: 180 (same texts, noise conditions and seeds)

| metric | mean A | mean B | diff (B−A) | p | effect size (d) |
|---|---|---|---|---|---|
| judge_score | 2.394 | 2.372 | -0.022 | 0.6342 | -0.02 |
| cosine_sim | 0.738 | 0.749 | +0.010 | 0.3139 | 0.04 |

**Conclusion:** on judge_score we cannot reject H0 (p = 0.634): no proven difference; on cosine_sim we cannot reject H0 (p = 0.314): no proven difference.

## Test 2: judge model (sonnet vs haiku), same finals

- A = `results/A.csv`, B = `results/A-judge-haiku.csv`
- change: only the judge model: sonnet -> haiku; same originals, finals, metrics and rubric
- **H0: version B is not different from version A** (two-sided paired permutation test, 10,000 sign flips, seed 0)
- pairs: 182 (same texts, noise conditions and seeds)

| metric | mean A | mean B | diff (B−A) | p | effect size (d) |
|---|---|---|---|---|---|
| judge_score | 2.390 | 2.137 | -0.253 | 0.0000 | -0.49 |

**Conclusion:** on judge_score we reject H0 (p = 0.000, diff -0.253).

