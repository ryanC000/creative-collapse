"""Measure 4: self-similarity by form. Owner: Task 3.

Original finding: haiku far more self-similar than other forms.
"""

from __future__ import annotations

import random
from collections import defaultdict
from itertools import combinations

from collapse import DEFAULT_SEED
from collapse.common.text import content_words

MAX_PAIRS = 2000  # above this many pairs in a form, sample MAX_PAIRS pairs with the seed


def jaccard(a: set[str], b: set[str]) -> float:
    """|a & b| / |a | b|; 0.0 when both sets are empty."""
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def self_similarity_by_form(records: list[dict], seed: int = DEFAULT_SEED) -> dict[str, float]:
    """Mean pairwise Jaccard of content-word sets (text.content_words) within each form.

    Only pairs with different prompt_ids count, so bootstrap copies of a poem aren't paired
    with themselves (a copy has Jaccard 1). Forms with no such pair are omitted. Use all
    pairs when there are at most MAX_PAIRS, otherwise sample MAX_PAIRS pairs with `seed`.
    Each form gets its own RNG (seeded from `seed` and the form name), so one form's result
    doesn't depend on others.
    """
    by_form: dict[str, list[tuple[str, set[str]]]] = defaultdict(list)
    for r in records:
        by_form[r["form"]].append((r["prompt_id"], set(content_words(r["poem"]))))

    out: dict[str, float] = {}
    for form in sorted(by_form):
        ids = [pid for pid, _ in by_form[form]]
        sets = [ws for _, ws in by_form[form]]
        pairs = [(i, j) for i, j in combinations(range(len(sets)), 2) if ids[i] != ids[j]]
        if not pairs:
            continue
        if len(pairs) > MAX_PAIRS:
            pairs = random.Random(f"{seed}:{form}").sample(pairs, MAX_PAIRS)
        out[form] = sum(jaccard(sets[i], sets[j]) for i, j in pairs) / len(pairs)
    return out
