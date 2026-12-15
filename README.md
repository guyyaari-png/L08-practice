# L08 · תרגול בכיתה (חלק ב׳, שקפים 28–40): 12 השלבים ונקודות הבקרה

**קוד קבוצה:** `guyy1444` · **מרצה:** רמי · עבודת יחיד: את תפקידי ה"נהג" וה"נווט" מילאתי בעצמי.

**מאגרים נפרדים של אותו שיעור:** שיעורי בית חלק 2, המשחק (ההגשה העיקרית): https://github.com/guyyaari-png/L08-catch-the-fake · שיעורי בית חלק 1 (בונוס): https://github.com/guyyaari-png/L08-evals-translation-loop

התרגול בוצע באותה תיקייה שעליה נבנו שיעורי הבית. לכן בחלק מהשלבים ההיקף גדול מהנדרש בכיתה: 6 טקסטים במקום 4, ו־198 מעגלים במקום 20. ✅ = נקודת בקרה שהמצגת מבקשת להראות למרצה.

| שלב | מה | הוכחה | תוצאה |
|---|---|---|---|
| 1 | תיקיות + הורדת מודל ההטמעה ברקע | `texts/ runs/ results/ .claude/agents/` | ‏`MODEL READY` (‏paraphrase-multilingual-MiniLM-L12-v2) |
| 2 | סט בדיקה: טקסטים בז'אנרים שונים עם מקרים קשים | [`texts/`](texts) | ‏6 טקסטים בפסיכולוגיה (68–89 מילים). ‏t4 כולל 2 שמות, מספרים, תאריך ושלילה. ‏t5 בעברית |
| 3 | שלושה סוכני תרגום, גרסה A (שורה אחת, haiku) | [`.claude/agents/`](.claude/agents), [`versions/A/`](versions/A) | ‏`translator-fr` · ‏`translator-he` · ‏`translator-en` |
| **4 ✅** | **מעגל ראשון דרך סוכני משנה + ניסוי זליגה** | [`runs/t1-loop.md`](runs/t1-loop.md) | ראו בהמשך |
| 5 | ‏`noise.py`: רעש אותיות ומילים, זרע קבוע | [`noise.py`](.claude/skills/translation-eval/scripts/noise.py) | ‏seed 42 פעמיים = פלט זהה, ‏seed 7 = פלט אחר. עובד גם בעברית |
| **6 ✅** | **‏`judge_tools.py`: משחזר את שקף 22** | `uv run …/judge_tools.py --selftest` | ‏ORIG/R1: לבנשטיין **0.73**, ‏cosine **0.98** · ‏ORIG/R3: לבנשטיין **0.76**, ‏cosine **0.68** |
| 7 | הסוכן השופט (sonnet), נבדק על ORIG מול R3 | [`runs/step7/judge-r3.json`](runs/step7/judge-r3.json) | ראו בהמשך |
| 8 | המתזמר `run_loop.py`: כל צעד = ‏`claude -p` חדש | [`results/A.csv`](results/A.csv), [`runs/log-A.jsonl`](runs/log-A.jsonl) | ‏182 מעגלים (במקום 20), כל טקסט ביניים בלוג |
| **9 ✅** | **גרף איכות מול רעש** | [`results/noise-A.png`](results/noise-A.png) | רעש מילים הורס יותר. ב־10% השופט כבר אומר "לא" (0.34), בזמן ש־cosine עוד 0.73 |
| **10 ✅** | **תיוג אנושי עיוור + מטריצת בלבול** | [`results/confusion.md`](results/confusion.md) | ‏40 תוויות. שופט: acc 0.78. ‏cosine ≥ 0.85: acc 0.68, ‏**10 FP** (למשל השם Bar הפך ל־Bahar, ו־cosine עדיין 0.93) |
| **11 ✅** | **גרסה B + מבחן השערת האפס** | [`results/ab.md`](results/ab.md) | ‏H0: ‏B לא טובה מ־A. ‏p = 0.63, ‏**לא הוכח שיפור** |
| 12 | ‏`evals.md`: רפלקציה | [`evals.md`](evals.md) | כולל ביקורת 10/90: מוצר 8%, בדיקה 92% |

## שלב 4 ✅ · מעגל עיוור וניסוי זליגה

**(א) מעגל עיוור:** שלוש קריאות **נפרדות** לסוכני משנה (`Agent` עם `translator-fr`, ואחריו ‏`-he` ו־`-en`). כל סוכן קיבל **רק** את הפלט של הקודם. ‏translator-he ו־translator-en לא ראו את המקור. **(ב) אותה שיחה:** את השלב האחרון תרגם הסשן המתאם בעצמו, אחרי שכבר קרא את המקור. ב־[`t1-loop.md`](runs/t1-loop.md) יש 5 גרסאות: מקור, צרפתית, עברית, סוף עיוור, סוף מאותה שיחה.

| | לבנשטיין | cosine | שינויים מהמקור |
|---|---|---|---|
| סוף עיוור | 0.86 | 0.997 | 11 שינויי ניסוח, משמעות זהה (120, eight-week, p < .05, השלילות נשמרו) |
| סוף מאותה שיחה | **1.00** | 1.000 | **אף אחד: זהה למקור, תו בתו** |

**למה הגרסה "מאותה שיחה" קרובה יותר למקור (שקף 14)?** כי היא בכלל לא תרגמה את העברית. היא **זכרה** את המקור, שכבר היה בחלון ההקשר. היא נראית מושלמת, אבל לא מודדת שום דבר על התרגום. זו זליגת הקשר. לכן כל צעד במתזמר (שלב 8) הוא סוכן חדש עם חלון הקשר נקי (שקף 15). הגרסה העיוורת היא המדידה הכנה: המשמעות שרדה והניסוח זז, ובדיוק בגלל זה לבנשטיין (0.86) מעניש מעגל תקין.

## שלב 7 · הסוכן השופט על ORIG מול R3

השופט קיבל רק שני קבצים, [`orig.txt`](runs/step7/orig.txt) ו־[`r3.txt`](runs/step7/r3.txt), **הריץ בעצמו** את `judge_tools.py` והחזיר:

```json
{"score": 1, "meaning_preserved": false, "names_ok": false, "numbers_ok": true, "negation_ok": false,
 "invented": false, "cosine_sim": 0.6845, "levenshtein_sim": 0.7595,
 "reason": "The negation was lost: 'did not approve' became 'approved'. The causal 'because' became the concessive 'although', and 'Cohen' became 'Kahn'."}
```

- ✔ **הוא באמת הריץ את הכלי:** הערכים שהחזיר זהים להרצה ישירה של `judge_tools.py` על אותם קבצים (0.6845 / 0.7595).
- ✔ **ההחלטה והנימוק נכונים:** ‏`meaning_preserved: false`, והנימוק מזכיר את השלילה שאבדה, גם את השם Cohen שהפך ל־Kahn.
- ✔ **שני מודלים שונים:** השופט הוא sonnet, והמתרגמים haiku. כלומר, מי שכתב לא בודק את עצמו.

שלושה שופטים בשופט אחד: לבנשטיין דירג את R3 השגוי **גבוה יותר** מ־R1 הנכון (0.76 מול 0.73). ‏cosine סידר נכון (0.68 מול 0.98). המחוון של מודל השפה נתן את הנימוק.

## מבנה

```text
L08-practice/
├── README.md                ← הקובץ הזה: 12 השלבים ונקודות הבקרה
├── evals.md                 ← שלב 12 (בגרסה המורחבת)
├── .claude/agents/          ← שלבים 3 ו־7: translator-fr|he|en.md · judge.md
├── .claude/skills/translation-eval/scripts/
│   noise.py (5) · judge_tools.py (6) · run_loop.py + claude_call.py (8) · plot.py (9)
│   human.py + label_server.py + evaluate_judges.py (10) · ab_test.py + rejudge.py (11)
├── versions/                ← A/ · B/ · judge.md
├── texts/                   ← t1..t6.txt
├── screenshots/             ← צילום לכל נקודת בקרה
├── runs/                    ← t1-loop.md + step4-*.txt (4) · step7/ (7) · log-A|B.jsonl (8)
└── results/                 ← A.csv · B.csv · noise-A.png (9) · human_a.csv · confusion.md|png (10) · ab.md (11)
```

## שקיפות

הקוד והסוכנים נבנו עם Claude Code. כל הקריאות למודלים אמיתיות, ומתועדות ב־`runs/`. התיוג האנושי (שלב 10) נעשה על ידי בלבד, בדף עיוור בלי ציונים.

## צילומי מסך

> צילומי מסך של פלט טרמינל: הפקודות הורצו מחדש ב־15.12.2026, והפלט האמיתי שלהן מוצג בחלון בסגנון טרמינל. צילומי דף (דף התיוג, דף המשחק) צולמו ישירות מהדפדפן.

| שלב | צילום |
|---|---|
| 1 · מודל ההטמעה ירד | [01-model-ready.jpg](screenshots/01-model-ready.jpg) |
| 2 · סט הבדיקה | [02-test-set.jpg](screenshots/02-test-set.jpg) |
| 3 · סוכני התרגום (A) והנחיית B | [03-agents.jpg](screenshots/03-agents.jpg) |
| **4 ✅** · מעגל עיוור מול אותה שיחה (זליגה) | [04-loop-leakage.jpg](screenshots/04-loop-leakage.jpg) |
| 5 · ‏noise.py: אותו זרע = אותו פלט | [05-noise-seeds.jpg](screenshots/05-noise-seeds.jpg) |
| **6 ✅** · judge_tools משחזר את שקף 22 | [06-judge-tools-selftest.jpg](screenshots/06-judge-tools-selftest.jpg) |
| 7 · השופט על ORIG מול R3 | [07-judge-agent-r3.jpg](screenshots/07-judge-agent-r3.jpg) |
| 8 · ‏run_loop.py גרסה A | [08-run-loop-A.jpg](screenshots/08-run-loop-A.jpg) |
| **9 ✅** · גרף איכות מול רעש | [results/noise-A.png](results/noise-A.png) |
| **10 ✅** · דף התיוג העיוור + מטריצות בלבול | [10-blind-labelling-page.jpg](screenshots/10-blind-labelling-page.jpg) · [10-confusion-matrices.jpg](screenshots/10-confusion-matrices.jpg) · [confusion.png](results/confusion.png) |
| **11 ✅** · גרסה B ו־p-value | [11-ab-test.jpg](screenshots/11-ab-test.jpg) |
