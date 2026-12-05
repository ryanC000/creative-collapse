"""Random baseline [added]: same vocabulary and lengths, no tendency to reuse words together.
Owner: Task 4.
"""

from __future__ import annotations

import random

from collapse import DEFAULT_SEED
from collapse.common.text import tokenize


def _refill(texts: list[str], rng: random.Random) -> list[str]:
    """Pool the tokens of every line in `texts`, shuffle, and refill each line to its
    original token count. Blank lines (stanza breaks) stay blank, and a line with no tokens
    (e.g. only a dash) is kept as it is, so body_lines still sees the same line count."""
    split = [[ln.strip() for ln in t.splitlines()] for t in texts]
    pool = [tok for lines in split for ln in lines for tok in tokenize(ln)]
    rng.shuffle(pool)
    it = iter(pool)
    out = []
    for lines in split:
        new = []
        for ln in lines:
            n = len(tokenize(ln))
            new.append(" ".join(next(it) for _ in range(n)) if n else ln)
        out.append("\n".join(new))
    return out


def shuffled_corpus(records: list[dict], seed: int = DEFAULT_SEED) -> list[dict]:
    """Pool every body token (collapse.common.text.tokenize) of this model's poems, shuffle,
    and refill each line to its original token count (lines from text.body_lines).
    Do the same for titles (untitled poems stay untitled). Keep every other field.

    Return new records; do not modify the input.
    """
    rng = random.Random(seed)
    poems = _refill([r["poem"] for r in records], rng)
    titled = [i for i, r in enumerate(records) if r.get("title") is not None]
    titles = dict(zip(titled, _refill([records[i]["title"] for i in titled], rng)))
    return [{**r, "poem": poems[i], "title": titles.get(i)} for i, r in enumerate(records)]
