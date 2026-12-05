"""Measure 1: recurring words. Owner: Task 3.

Original finding: "light" in ~50% of poems, "time" in ~40%.
"""

from __future__ import annotations


def word_share(records: list[dict], top_k: int = 20) -> list[dict]:
    """Share of poems whose body contains each word at least once.

    Words come from collapse.common.text.content_words (stopwords and words < 3 letters
    removed). Returns the top_k as [{"word": "light", "share": 0.47}, ...], sorted by share
    descending, ties broken alphabetically.
    """
    raise NotImplementedError("Task 3: word_share")
