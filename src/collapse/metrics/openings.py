"""Measure 2: recycled openings. Owner: Task 3.

Original finding: "In twilight's hush" opens 16.8% of Llama poems.
"""

from __future__ import annotations


def opening(poem: str, n: int = 3) -> str:
    """First n tokens of the body, stopwords KEPT, normalized, joined by spaces.

    Runs across line breaks if line 1 is shorter than n words.
    'In Twilight's Hush, the river...' -> "in twilight's hush"
    """
    raise NotImplementedError("Task 3: opening")


def opening_stats(records: list[dict], top_k: int = 10) -> dict:
    """{"top": [{"opening": "in the hush", "share": 0.17}, ...], "top1_share": 0.17}

    share = poems with that opening / all poems. Sorted by share desc, ties alphabetical.
    """
    raise NotImplementedError("Task 3: opening_stats")
