# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""judge_tools.py - the judge's numeric tools.

levenshtein_sim(a, b) = 1 - distance / max(len)
cosine_sim(a, b)      = dot product of normalized embeddings
                        (paraphrase-multilingual-MiniLM-L12-v2)
cosine_dist           = 1 - cosine_sim

CLI: uv run judge_tools.py FILE_A FILE_B   -> JSON
     uv run judge_tools.py --selftest      -> table from slide 22
"""
import json
import sys
from functools import lru_cache

from rapidfuzz.distance import Levenshtein

MODEL = "paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL)


def levenshtein_sim(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    return 1 - Levenshtein.distance(a, b) / max(len(a), len(b))


def embed(texts):
    return _model().encode(list(texts), normalize_embeddings=True)


def cosine_sim(a: str, b: str) -> float:
    va, vb = embed([a, b])
    return float(va @ vb)


def metrics(a: str, b: str) -> dict:
    c = cosine_sim(a, b)
    return {"levenshtein_sim": round(levenshtein_sim(a, b), 4),
            "cosine_sim": round(c, 4), "cosine_dist": round(1 - c, 4)}


def selftest():
    orig = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
    r1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
    r3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."
    print(f"{'pair':<12}{'levenshtein':>12}{'cosine':>8}{'cos_dist':>10}")
    for name, r in [("ORIG vs R1", r1), ("ORIG vs R3", r3)]:
        m = metrics(orig, r)
        print(f"{name:<12}{m['levenshtein_sim']:>12.2f}{m['cosine_sim']:>8.2f}{m['cosine_dist']:>10.2f}")


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    if len(sys.argv) != 3:
        sys.exit("usage: judge_tools.py FILE_A FILE_B | --selftest")
    a, b = (open(f, encoding="utf-8").read().strip() for f in sys.argv[1:])
    print(json.dumps(metrics(a, b)))


if __name__ == "__main__":
    main()
