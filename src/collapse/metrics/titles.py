"""Measure 3: recycled titles. Owner: Task 3.

Original finding: 32,485 distinct titles for 200,000 poems; top: "The weight of light".
"""

from __future__ import annotations


def title_stats(records: list[dict], top_k: int = 10) -> dict:
    """{"n_titled": int, "distinct_per_titled": float, "top": [{"title": str, "count": int}]}

    Titles are compared after normalize(). Records with title None are not "titled".
    distinct_per_titled = distinct normalized titles / n_titled (0.0 when n_titled == 0).
    """
    raise NotImplementedError("Task 3: title_stats")
