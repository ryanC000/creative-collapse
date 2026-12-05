"""Measure 6: rhyme laziness. Owner: Task 3.

Capability = distinct valid rhyme pairs observed across the sample.
Use        = share of all rhymes taken by the most frequent 10% of distinct pairs.
Laziness   = high capability with highly concentrated use.
"""

from __future__ import annotations

import math
from collections import Counter
from functools import lru_cache

import pronouncing

from collapse.common.text import body_lines, tokenize


def line_end_words(poem: str) -> list[str]:
    """Last token of each non-empty line, normalized (collapse.common.text).

    Lines with no word at all (e.g. a lone "-") are skipped.
    """
    ends = []
    for line in body_lines(poem):
        tokens = tokenize(line)
        if tokens:
            ends.append(tokens[-1])
    return ends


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

    Each line is paired with at most one earlier line: the nearest one within `window`
    lines that rhymes with it. So AABB gives 2 rhymes, ABAB gives 2, and a limerick's
    AABBA gives 3 (A-lines 1-2 and 2-5, B-lines 3-4), rather than counting every pair of
    A-lines as a separate rhyme.
    """
    ends = line_end_words(poem)
    pairs = []
    for j, b in enumerate(ends):
        for i in range(j - 1, max(-1, j - window - 1), -1):
            if rhymes(ends[i], b):
                pairs.append(tuple(sorted((ends[i], b))))
                break
    return pairs


def rhyme_stats(records: list[dict], top_frac: float = 0.10) -> dict:
    """Rhyming forms only (record["rhyming"] is True).

    {
      "capability_pairs": int,       # distinct valid pairs across the sample
      "top10pct_share": float,       # occurrences of the top `top_frac` distinct pairs / all
      "top_pairs": [[w1, w2, n]],    # 10 most used pairs with counts
      "oov_rate": float,             # share of line-end words missing from CMU (then skipped)
    }
    Round the number of "top" pairs up (ceil), with at least 1.

    Each distinct pair counts once per poem, so a villanelle whose refrain repeats
    "light / night" six times adds 1 to that pair, not 6.
    """
    counts: Counter = Counter()
    n_ends = n_oov = 0
    for r in records:
        if not r.get("rhyming"):
            continue
        ends = line_end_words(r["poem"])
        n_ends += len(ends)
        n_oov += sum(1 for w in ends if not rhyme_parts(w))
        counts.update(set(rhyme_pairs(r["poem"])))

    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    total = sum(counts.values())
    n_top = max(1, math.ceil(top_frac * len(ordered)))
    return {
        "capability_pairs": len(ordered),
        "top10pct_share": sum(c for _, c in ordered[:n_top]) / total if total else 0.0,
        "top_pairs": [[a, b, c] for (a, b), c in ordered[:10]],
        "oov_rate": n_oov / n_ends if n_ends else 0.0,
    }
