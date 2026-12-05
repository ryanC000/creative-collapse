"""Measure 5: model-specific vocabulary (cross-model; run in score.py's second pass).
Owner: Task 3.
"""

from __future__ import annotations


def top_words(records: list[dict], k: int = 50) -> list[str]:
    """The k words with the highest share of poems (same counting as words.word_share)."""
    raise NotImplementedError("Task 3: top_words")


def top50_overlap(by_model: dict[str, list[dict]]) -> dict[str, dict[str, float]]:
    """Jaccard overlap between every pair of models' top-50 words.

    {"model_a": {"model_b": 0.38, ...}, ...}; a model is not compared with itself.
    """
    raise NotImplementedError("Task 3: top50_overlap")


def overrepresented(
    model_records: list[dict], other_records: list[dict], k: int = 20, min_poems: int = 10
) -> list[str]:
    """Words this model favours. Rank by (share here + 0.01) / (share in others + 0.01),
    keeping only words that appear in at least `min_poems` of this model's poems.
    Return the top k words, highest ratio first."""
    raise NotImplementedError("Task 3: overrepresented")
