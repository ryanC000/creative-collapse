"""Measure 1: recurring words. Owner: Task 3.

Original finding: "light" in ~50% of poems, "time" in ~40%.
"""

from __future__ import annotations

from collections import Counter

from collapse.common.text import content_words


def doc_freq(records: list[dict]) -> Counter:
    """Number of poems whose body contains each content word at least once."""
    counts: Counter = Counter()
    for r in records:
        counts.update(set(content_words(r["poem"])))
    return counts


def poem_key(record: dict, index: int) -> str:
    """Identity of a poem for repeat counting: its prompt_id. Bootstrap resamples contain
    copies of the same poem, and a copy is not a repeat. Falls back to the position."""
    return record.get("prompt_id") or f"#{index}"


def ranked(counts: Counter) -> list[tuple[str, int]]:
    """Sort by count descending, ties broken alphabetically."""
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def word_share(records: list[dict], top_k: int = 20) -> list[dict]:
    """Share of poems whose body contains each word at least once.

    Words come from collapse.common.text.content_words (stopwords and words < 3 letters
    removed). Returns the top_k as [{"word": "light", "share": 0.47}, ...], sorted by share
    descending, ties broken alphabetically.
    """
    n = len(records)
    if n == 0:
        return []
    return [{"word": w, "share": c / n} for w, c in ranked(doc_freq(records))[:top_k]]
