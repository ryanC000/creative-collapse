"""Measure 5: model-specific vocabulary (cross-model; run in score.py's second pass).
Owner: Task 3.
"""

from __future__ import annotations

from collapse.metrics.similarity import jaccard
from collapse.metrics.words import doc_freq, ranked


def top_words(records: list[dict], k: int = 50) -> list[str]:
    """The k words with the highest share of poems (same counting as words.word_share)."""
    return [w for w, _ in ranked(doc_freq(records))[:k]]


def top50_overlap(by_model: dict[str, list[dict]]) -> dict[str, dict[str, float]]:
    """Jaccard overlap between every pair of models' top-50 words.

    {"model_a": {"model_b": 0.38, ...}, ...}; a model is not compared with itself.
    """
    tops = {m: set(top_words(rs, k=50)) for m, rs in by_model.items()}
    return {a: {b: jaccard(tops[a], tops[b]) for b in tops if b != a} for a in tops}


def overrepresented(
    model_records: list[dict], other_records: list[dict], k: int = 20, min_poems: int = 10
) -> list[str]:
    """Words this model favours. Rank by (share here + 0.01) / (share in others + 0.01),
    keeping only words that appear in at least `min_poems` of this model's poems.
    Return the top k words, highest ratio first."""
    if not model_records:
        return []
    mine, theirs = doc_freq(model_records), doc_freq(other_records)
    n_mine, n_theirs = len(model_records), len(other_records)

    def ratio(w: str) -> float:
        other_share = theirs[w] / n_theirs if n_theirs else 0.0
        return (mine[w] / n_mine + 0.01) / (other_share + 0.01)

    kept = [w for w, c in mine.items() if c >= min_poems]
    return sorted(kept, key=lambda w: (-ratio(w), w))[:k]
