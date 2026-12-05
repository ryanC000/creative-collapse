"""Bootstrap confidence intervals. Owner: Task 4.

Resamples hold copies of the same record (same `prompt_id`). A copy must not count as a
repeated opening, phrase or title: Task 3's measures count repeats only across different
`prompt_id`s, so resamples keep each record as it is (see test_bootstrap_copies_are_not_repeats).
"""

from __future__ import annotations

import math
import random
from typing import Callable

import numpy as np

from collapse import DEFAULT_SEED


def resample(records: list[dict], rng: random.Random) -> list[dict]:
    """One bootstrap resample: len(records) draws with replacement (the same dicts, not copies)."""
    n = len(records)
    return [records[rng.randrange(n)] for _ in range(n)]


def bootstrap_cis(
    records: list[dict],
    scalars_fn: Callable[[list[dict]], dict[str, float]],
    B: int = 1000,
    seed: int = DEFAULT_SEED,
    alpha: float = 0.05,
) -> dict[str, tuple[float, float]]:
    """Intervals for every scalar `scalars_fn` returns, computing them all from one pass per
    resample (scalars_fn runs B times in total, not B times per scalar).

    A scalar missing or NaN in some resamples (e.g. a form that wasn't drawn) gets its interval
    from the resamples that have it; a scalar no resample has is left out.
    """
    if not records:
        raise ValueError("bootstrap_cis: no records")
    rng = random.Random(seed)
    values: dict[str, list[float]] = {}
    for _ in range(B):
        for name, v in scalars_fn(resample(records, rng)).items():
            if v is not None and not math.isnan(v):
                values.setdefault(name, []).append(v)
    q = [100 * alpha / 2, 100 * (1 - alpha / 2)]
    return {name: tuple(float(x) for x in np.percentile(vs, q)) for name, vs in values.items()}


def bootstrap_ci(
    records: list[dict],
    metric_fn: Callable[[list[dict]], float],
    B: int = 1000,
    seed: int = DEFAULT_SEED,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Resample records with replacement B times; return the (alpha/2, 1 - alpha/2)
    percentiles of metric_fn over the resamples. For many scalars at once use bootstrap_cis."""
    cis = bootstrap_cis(records, lambda rs: {"x": metric_fn(rs)}, B=B, seed=seed, alpha=alpha)
    return cis.get("x", (float("nan"), float("nan")))


def headline_scalars(sections: dict) -> dict[str, float]:
    """Flatten score sections into the scalar names used as keys of `baseline` and `ci`.

    Keys: word_share_top1, opening_top1_share, opening_repeated_share, distinct_per_titled,
          self_sim_<form> (one per form), phrase_top1_share, cross_subject_jaccard,
          same_subject_jaccard, rhyme_top10pct_share. Each appears only if its section
          (and, for the newer keys, its field) is present.
    """
    out: dict[str, float] = {}
    if "word_share" in sections:
        top = sections["word_share"]["top"]
        out["word_share_top1"] = top[0]["share"] if top else 0.0
    if "openings" in sections:
        out["opening_top1_share"] = sections["openings"]["top1_share"]
        _put(out, "opening_repeated_share", sections["openings"].get("repeated_share"))
    if "titles" in sections:
        out["distinct_per_titled"] = sections["titles"]["distinct_per_titled"]
    if "self_similarity" in sections:
        for form, v in sections["self_similarity"]["by_form"].items():
            out[f"self_sim_{form}"] = v
    if "phrases" in sections:
        top = sections["phrases"].get("top")
        if top is not None:
            out["phrase_top1_share"] = top[0]["share"] if top else 0.0
    if "cross_subject" in sections:
        cs = sections["cross_subject"]
        _put(out, "cross_subject_jaccard", cs.get("mean_jaccard"))
        _put(out, "same_subject_jaccard", cs.get("same_subject_mean_jaccard"))
    if "rhyme" in sections:
        out["rhyme_top10pct_share"] = sections["rhyme"]["top10pct_share"]
    return out


def _put(out: dict, key: str, value) -> None:
    if value is not None:
        out[key] = value
