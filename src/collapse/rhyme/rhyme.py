"""Measure 6: rhyme laziness. Owner: Task 4.

Capability = distinct valid rhyme pairs observed across the sample.
Use        = share of all rhymes taken by the most frequent 10% of distinct pairs.
Laziness   = high capability with highly concentrated use.
"""

from __future__ import annotations

from functools import lru_cache

import pronouncing


def line_end_words(poem: str) -> list[str]:
    """Last token of each non-empty line, normalized (collapse.common.text)."""
    raise NotImplementedError("Task 4: line_end_words")


@lru_cache(maxsize=None)
def _rhyme_parts(word: str) -> frozenset[str]:
    return frozenset(pronouncing.rhyming_part(p) for p in pronouncing.phones_for_word(word))


def rhyme_parts(word: str) -> set[str]:
    """Rhyming parts of every CMU pronunciation of `word` (empty if out of dictionary)."""
    return set(_rhyme_parts(word))


def rhymes(a: str, b: str) -> bool:
    if a == b:  # repeating a word is not a rhyme
        return False
    pa, pb = rhyme_parts(a), rhyme_parts(b)
    return bool(pa and pb and pa & pb)


def rhyme_pairs(poem: str, window: int = 4) -> list[tuple[str, str]]:
    """Compare line-end words at most `window` lines apart (covers AABB, ABAB, ABBA).

    Return sorted (word1, word2) tuples (word1 <= word2) for pairs that rhyme.
    """
    raise NotImplementedError("Task 4: rhyme_pairs")


def rhyme_stats(records: list[dict], top_frac: float = 0.10) -> dict:
    """Rhyming forms only (record["rhyming"] is True).

    {
      "capability_pairs": int,       # distinct valid pairs across the sample
      "top10pct_share": float,       # occurrences of the top `top_frac` distinct pairs / all
      "top_pairs": [[w1, w2, n]],    # 10 most used pairs with counts
      "oov_rate": float,             # share of line-end words missing from CMU (then skipped)
    }
    Round the number of "top" pairs up (ceil), with at least 1.
    """
    raise NotImplementedError("Task 4: rhyme_stats")
