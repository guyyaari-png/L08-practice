# Judging the judges · results/A.csv

Positive = meaning kept. Human label = rater A (blind; no scores shown while labelling).

## Confusion matrices (n = 40 human labels)

|                      |   TP |   FP |   FN |   TN |   acc |   prec |   rec |
|:---------------------|-----:|-----:|-----:|-----:|------:|-------:|------:|
| judge agent (sonnet) |    8 |    3 |    6 |   23 |  0.78 |   0.73 |  0.57 |
| cosine >= 0.85       |   11 |   10 |    3 |   16 |  0.68 |   0.52 |  0.79 |
| judge A-judge-haiku  |    8 |    5 |    6 |   21 |  0.72 |   0.62 |  0.57 |

cosine >= 0.85 passed **10** outputs the human called broken (false positives). Examples:

- `t5|char|0.3|43` cosine 0.86, judge 2: Lost the researcher's name (Dr. Shira Alon) and gender; changed adolescents/middle-school students to adults/volunteers; invented 'single intensive session' and 'representative sample'; the finding of no change in grades became 'no lasting change in measured variables', and the caution about a national program was altered. Numbers (2019, 64, 20 min, 3x/week, 6 weeks, 30%) kept.
- `t4|char|0.1|43` cosine 0.93, judge 3: Surname changed from 'Bar' to 'Bahar' (name not preserved); numbers (1998, 42, 15, 72%, 80), negation, and core meaning are intact; 'later' dropped from Ron's replication is minor.
- `t4|char|0.2|42` cosine 0.93, judge 2: Names corrupted: 'Noa Bar' became 'Nina Bar', colleague 'Eitan Ron' was dropped and later appears as an invented 'Puken'. Numbers (1998, 42, 15, 72%, 80) and negations are kept, and the core finding is intact.

## Cosine threshold sweep 0.60–0.95

Cost = 2×FP + FN (a broken translation that passes is worse than a good one sent back for review). **Recommended threshold: 0.95** (FP 1, FN 9, accuracy 0.75).

|    t |   TP |   FP |   FN |   TN |   acc |   prec |   rec |
|-----:|-----:|-----:|-----:|-----:|------:|-------:|------:|
| 0.60 |   14 |   19 |    0 |    7 |  0.53 |   0.42 |  1.00 |
| 0.65 |   14 |   19 |    0 |    7 |  0.53 |   0.42 |  1.00 |
| 0.70 |   14 |   17 |    0 |    9 |  0.57 |   0.45 |  1.00 |
| 0.75 |   12 |   15 |    2 |   11 |  0.57 |   0.44 |  0.86 |
| 0.80 |   12 |   12 |    2 |   14 |  0.65 |   0.50 |  0.86 |
| 0.85 |   11 |   10 |    3 |   16 |  0.68 |   0.52 |  0.79 |
| 0.90 |    9 |    6 |    5 |   20 |  0.72 |   0.60 |  0.64 |
| 0.95 |    5 |    1 |    9 |   25 |  0.75 |   0.83 |  0.36 |
