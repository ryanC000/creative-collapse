"""Random baseline [added]: same vocabulary and lengths, no tendency to reuse words together.
Owner: Task 4.
"""

from __future__ import annotations

from collapse import DEFAULT_SEED


def shuffled_corpus(records: list[dict], seed: int = DEFAULT_SEED) -> list[dict]:
    """Pool every body token (collapse.common.text.tokenize) of this model's poems, shuffle,
    and refill each line to its original token count (lines from text.body_lines).
    Do the same for titles (untitled poems stay untitled). Keep every other field.

    Return new records; do not modify the input.
    """
    raise NotImplementedError("Task 4: shuffled_corpus")
