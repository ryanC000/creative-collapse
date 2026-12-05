"""Measure 3: recycled titles. Owner: Task 3.

Original finding: 32,485 distinct titles for 200,000 poems; top: "The weight of light".
"""

from __future__ import annotations

from collections import Counter

from collapse.common.text import normalize
from collapse.metrics.words import poem_key, ranked


def title_stats(records: list[dict], top_k: int = 10) -> dict:
    """{"n_titled": int, "distinct_per_titled": float, "top": [{"title": str, "count": int}]}

    Titles are compared after normalize(). Records with title None are not "titled"
    (nor are titles that normalize to nothing, e.g. "***").
    distinct_per_titled = distinct normalized titles / n_titled (0.0 when n_titled == 0).
    All three count each prompt_id once, so bootstrap copies of a poem don't look like
    recycled titles. (In a real run every prompt_id is unique, so nothing changes.)
    """
    seen: set[str] = set()
    titles = []
    for i, r in enumerate(records):
        key = poem_key(r, i)
        if key in seen or not r.get("title"):
            continue
        seen.add(key)
        if t := normalize(r["title"]):
            titles.append(t)
    counts = Counter(titles)
    n = len(titles)
    return {
        "n_titled": n,
        "distinct_per_titled": len(counts) / n if n else 0.0,
        "top": [{"title": t, "count": c} for t, c in ranked(counts)[:top_k]],
    }
