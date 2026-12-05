"""Measure 2: recycled openings. Owner: Task 3.

Original finding: "In twilight's hush" opens 16.8% of Llama poems.
"""

from __future__ import annotations

from collections import Counter

from collapse.common.text import tokenize
from collapse.metrics.words import poem_key, ranked


def opening(poem: str, n: int = 3) -> str:
    """First n tokens of the body, stopwords KEPT, normalized, joined by spaces.

    Runs across line breaks if line 1 is shorter than n words.
    'In Twilight's Hush, the river...' -> "in twilight's hush"
    """
    return " ".join(tokenize(poem)[:n])


def opening_stats(records: list[dict], top_k: int = 10) -> dict:
    """{"top": [{"opening": "in the hush", "share": 0.17}, ...], "top1_share": 0.17,
        "repeated_share": 0.41}

    share = poems with that opening / all poems. Sorted by share desc, ties alphabetical.
    repeated_share = share of poems whose opening also opens a poem with a different
    prompt_id (independent of sample size; bootstrap copies of a poem aren't repeats).
    """
    n = len(records)
    if n == 0:
        return {"top": [], "top1_share": 0.0, "repeated_share": 0.0}
    openings = [opening(r["poem"]) for r in records]
    counts = Counter(o for o in openings if o)
    top = [{"opening": o, "share": c / n} for o, c in ranked(counts)[:top_k]]
    prompts_per_opening: dict[str, set] = {}
    for i, (r, o) in enumerate(zip(records, openings)):
        if o:
            prompts_per_opening.setdefault(o, set()).add(poem_key(r, i))
    repeated = sum(1 for o in openings if o and len(prompts_per_opening[o]) >= 2) / n
    return {"top": top, "top1_share": top[0]["share"] if top else 0.0, "repeated_share": repeated}
