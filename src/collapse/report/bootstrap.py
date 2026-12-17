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


# Set in the parent just before a fork pool starts; forked workers inherit them, so
# scalars_fn may be a closure (it is never pickled).
_JOB: tuple[list[dict], Callable[[list[dict]], dict[str, float]]] | None = None


def _run_resample(indices: list[int]) -> dict[str, float]:
    records, scalars_fn = _JOB
    return scalars_fn([records[i] for i in indices])


def _resample_indices(n: int, B: int, seed: int) -> list[list[int]]:
    """The B resamples as index lists, drawn exactly as `resample` draws them (same rng calls),
    so results don't depend on how many workers run them."""
    rng = random.Random(seed)
    return [[rng.randrange(n) for _ in range(n)] for _ in range(B)]


def _scalar_results(records, scalars_fn, index_lists, workers: int) -> list[dict[str, float]]:
    global _JOB
    import multiprocessing as mp
    # Without fork (Windows), run serially: spawn would have to pickle scalars_fn, which may be
    # a closure. Results are the same for any number of workers.
    if workers <= 1 or len(index_lists) < 2 or "fork" not in mp.get_all_start_methods():
        return [scalars_fn([records[i] for i in idx]) for idx in index_lists]
    _JOB = (records, scalars_fn)
    try:
        with mp.get_context("fork").Pool(workers) as pool:
            chunk = max(1, len(index_lists) // (workers * 8))
            return pool.map(_run_resample, index_lists, chunksize=chunk)
    finally:
        _JOB = None


def bootstrap_cis(
    records: list[dict],
    scalars_fn: Callable[[list[dict]], dict[str, float]],
    B: int = 1000,
    seed: int = DEFAULT_SEED,
    alpha: float = 0.05,
    workers: int = 1,
    bounds: tuple[float, float] | None = (0.0, 1.0),
) -> dict[str, tuple[float, float]]:
    """Intervals for every scalar `scalars_fn` returns, computing them all from one pass per
    resample (scalars_fn runs once on `records` and B times on resamples, not per scalar).

    Intervals are centred on the estimate: [est - (median - q_lo), est + (q_hi - median)],
    where q_lo, q_hi and median come from the resamples. Plain percentile intervals are
    biased for the repeat-counting measures (repeated openings, title reuse, rhyme
    concentration): copies of a poem in a resample are not repeats (see module docstring),
    so a resample of n draws holds only ~0.63n distinct poems and has fewer repeats than
    the sample, which put the estimate outside its own percentile interval. Re-centring keeps
    the resample spread and removes that shift; for unbiased scalars median ~ est, so the
    interval is about the same as before.

    `workers` > 1 runs resamples in a fork pool (serially where fork is unavailable, e.g.
    Windows); results are identical for any `workers`.
    `bounds` clips intervals (every headline scalar is a share in [0, 1]); None to skip.

    A scalar missing or NaN in some resamples (e.g. a form that wasn't drawn) gets its interval
    from the resamples that have it; a scalar no resample has is left out. A scalar with
    resamples but no estimate gets the plain percentile interval.
    """
    if not records:
        raise ValueError("bootstrap_cis: no records")
    estimate = scalars_fn(records)
    index_lists = _resample_indices(len(records), B, seed)
    values: dict[str, list[float]] = {}
    for result in _scalar_results(records, scalars_fn, index_lists, workers):
        for name, v in result.items():
            if v is not None and not math.isnan(v):
                values.setdefault(name, []).append(v)
    q = [100 * alpha / 2, 50.0, 100 * (1 - alpha / 2)]
    out = {}
    for name, vs in values.items():
        q_lo, med, q_hi = (float(x) for x in np.percentile(vs, q))
        est = estimate.get(name)
        if est is not None and not math.isnan(est):
            lo, hi = est - (med - q_lo), est + (q_hi - med)
        else:
            lo, hi = q_lo, q_hi
        if bounds is not None:
            lo, hi = max(bounds[0], lo), min(bounds[1], hi)
        out[name] = (lo, hi)
    return out


def bootstrap_ci(
    records: list[dict],
    metric_fn: Callable[[list[dict]], float],
    B: int = 1000,
    seed: int = DEFAULT_SEED,
    alpha: float = 0.05,
    workers: int = 1,
    bounds: tuple[float, float] | None = (0.0, 1.0),
) -> tuple[float, float]:
    """Resample records with replacement B times; return the (1 - alpha) interval of
    metric_fn, centred on the estimate as in bootstrap_cis. For many scalars use bootstrap_cis."""
    cis = bootstrap_cis(records, lambda rs: {"x": metric_fn(rs)}, B=B, seed=seed, alpha=alpha,
                        workers=workers, bounds=bounds)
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
