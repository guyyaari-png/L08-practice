"""noise.py - controlled, reproducible noise for the translation loop.

char_noise: a fraction `level` of the letters is replaced by a keyboard
neighbour, deleted, or swapped with the next letter.
word_noise: a fraction `level` of the words is replaced by random unrelated words.
Works for English and Hebrew. Same seed -> same output. Punctuation is kept.

CLI: uv run noise.py FILE --type char|word --level 0.2 --seed 42
"""
import argparse
import random
import re

EN_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
HE_ROWS = ["קראטוןםפ", "שדגכעיחלךף", "זסבהנמצתץ"]
EN_WORDS = ["banana", "spaceship", "violin", "pillow", "volcano", "giraffe", "teapot",
            "rocket", "umbrella", "penguin", "carpet", "trumpet", "cactus", "lantern"]
HE_WORDS = ["בננה", "חללית", "כינור", "כרית", "הר געש", "ג'ירפה", "קומקום",
            "טיל", "מטרייה", "פינגווין", "שטיח", "חצוצרה", "קקטוס", "פנס"]
HEBREW = re.compile(r"[֐-׿]")


def is_hebrew(text: str) -> bool:
    return len(HEBREW.findall(text)) > len(re.findall(r"[A-Za-z]", text))


def _neighbours(rows):
    nb = {}
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            cand = []
            for dr in (-1, 0, 1):
                rr = r + dr
                if 0 <= rr < len(rows):
                    for dc in (-1, 0, 1):
                        cc = c + dc
                        if (dr or dc) and 0 <= cc < len(rows[rr]):
                            cand.append(rows[rr][cc])
            nb[ch] = cand
    return nb


EN_NB, HE_NB = _neighbours(EN_ROWS), _neighbours(HE_ROWS)


def char_noise(text: str, level: float, seed: int) -> str:
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, ch in enumerate(chars) if ch.isalpha()]
    k = round(level * len(letters))
    targets = sorted(rng.sample(letters, k)) if k else []
    deleted = set()
    for i in targets:
        if i in deleted:
            continue
        op = rng.choice(["replace", "delete", "swap"])
        ch = chars[i]
        if op == "replace":
            nb = HE_NB.get(ch) or EN_NB.get(ch.lower())
            if nb:
                new = rng.choice(nb)
                chars[i] = new.upper() if ch.isupper() else new
        elif op == "delete":
            chars[i] = ""
            deleted.add(i)
        elif i + 1 < len(chars) and chars[i + 1].isalpha():
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
    return "".join(chars)


def word_noise(text: str, level: float, seed: int) -> str:
    rng = random.Random(seed)
    vocab = HE_WORDS if is_hebrew(text) else EN_WORDS
    tokens = re.split(r"(\s+)", text)
    words = [i for i, t in enumerate(tokens) if re.search(r"\w", t)]
    k = round(level * len(words))
    for i in (rng.sample(words, k) if k else []):
        m = re.match(r"^(\W*)(.*?)(\W*)$", tokens[i], re.S)
        tokens[i] = m.group(1) + rng.choice(vocab) + m.group(3)
    return "".join(tokens)


def apply_noise(text: str, kind: str, level: float, seed: int) -> str:
    if kind == "none" or level == 0:
        return text
    return (char_noise if kind == "char" else word_noise)(text, level, seed)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--type", choices=["char", "word", "none"], default="char")
    p.add_argument("--level", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    text = open(a.file, encoding="utf-8").read()
    print(apply_noise(text, a.type, a.level, a.seed))


if __name__ == "__main__":
    main()
