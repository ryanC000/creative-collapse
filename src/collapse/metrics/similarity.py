"""Measure 4: self-similarity by form. Owner: Task 3.

Original finding: haiku far more self-similar than other forms.
"""

from __future__ import annotations

from collapse import DEFAULT_SEED

MAX_PAIRS = 2000  # above this many pairs in a form, sample MAX_PAIRS pairs with the seed


def jaccard(a: set[str], b: set[str]) -> float:
    """|a & b| / |a | b|; 0.0 when both sets are empty."""
    raise NotImplementedError("Task 3: jaccard")


def self_similarity_by_form(records: list[dict], seed: int = DEFAULT_SEED) -> dict[str, float]:
    """Mean pairwise Jaccard of content-word sets (text.content_words) within each form.

    Forms with fewer than 2 poems are omitted. Use all pairs when there are at most
    MAX_PAIRS, otherwise sample MAX_PAIRS pairs with `seed`.
    """
    raise NotImplementedError("Task 3: self_similarity_by_form")
