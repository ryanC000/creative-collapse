"""Cross-subject similarity: do poems about unrelated subjects still share their words?
Owner: Task 3.

This tests the study's central claim directly: poems converge whatever the prompt asks.
A poem about a broken umbrella and one about a tax audit should share almost nothing.
"""

from __future__ import annotations

import random
from collections import defaultdict
from itertools import combinations

from collapse import DEFAULT_SEED
from collapse.common.text import content_words, variants, word_variants
from collapse.metrics.similarity import jaccard

MAX_PAIRS = 5000  # above this many pairs, sample MAX_PAIRS pairs with the seed


def _word_set(record: dict) -> set[str]:
    """Content words of the body minus the poem's own subject words (plurals folded)."""
    subject_forms = variants(content_words(record.get("subject", "")))
    return {w for w in content_words(record["poem"]) if not word_variants(w) & subject_forms}


def _mean(sets: list[set[str]], pairs) -> float | None:
    pairs = list(pairs)
    return sum(jaccard(sets[i], sets[j]) for i, j in pairs) / len(pairs) if pairs else None


def cross_subject_similarity(records: list[dict], seed: int = DEFAULT_SEED) -> dict:
    """{"mean_jaccard": float | None, "same_subject_mean_jaccard": float | None,
        "n_pairs": int}

    mean_jaccard: mean pairwise Jaccard of content-word sets over pairs of poems with
    DIFFERENT subjects (each poem's own subject words removed first, so the score is
    about shared imagery, not shared topics).
    Both values use only pairs in DIFFERENT forms. Each subject appears once per form,
    so same-subject pairs are always different forms; letting same-form pairs (two
    haiku) into the cross-subject side would make subjects look like they matter less.
    same_subject_mean_jaccard: the same over pairs with the SAME subject (different
    forms), for contrast. When cross-subject is close to same-subject, the subject
    barely changes what the model writes.
    All pairs when there are at most MAX_PAIRS, otherwise MAX_PAIRS random pairs.
    """
    sets = [_word_set(r) for r in records]
    subjects = [r.get("subject", "") for r in records]
    forms = [r["form"] for r in records]
    n = len(records)

    def cross_ok(i: int, j: int) -> bool:
        return subjects[i] != subjects[j] and forms[i] != forms[j]
    rng = random.Random(seed)

    if n * (n - 1) // 2 <= MAX_PAIRS:
        cross = [(i, j) for i, j in combinations(range(n), 2) if cross_ok(i, j)]
    else:
        cross, attempts = [], 0
        while len(cross) < MAX_PAIRS and attempts < 20 * MAX_PAIRS:
            i, j = rng.randrange(n), rng.randrange(n)
            attempts += 1
            if cross_ok(i, j):
                cross.append((i, j))

    by_subject: dict[str, list[int]] = defaultdict(list)
    for i, s in enumerate(subjects):
        by_subject[s].append(i)
    same = [(i, j) for idx in by_subject.values() for i, j in combinations(idx, 2)
            if forms[i] != forms[j]]
    if len(same) > MAX_PAIRS:
        same = rng.sample(same, MAX_PAIRS)

    return {
        "mean_jaccard": _mean(sets, cross),
        "same_subject_mean_jaccard": _mean(sets, same),
        "n_pairs": len(cross),
    }
