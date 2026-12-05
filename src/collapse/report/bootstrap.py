"""Bootstrap confidence intervals. Owner: Task 4."""

from __future__ import annotations

from typing import Callable

from collapse import DEFAULT_SEED


def bootstrap_ci(
    records: list[dict],
    metric_fn: Callable[[list[dict]], float],
    B: int = 1000,
    seed: int = DEFAULT_SEED,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Resample records with replacement B times; return the (alpha/2, 1 - alpha/2)
    percentiles of metric_fn over the resamples. Use B=200 for self-similarity (slow)."""
    raise NotImplementedError("Task 4: bootstrap_ci")


def headline_scalars(sections: dict) -> dict[str, float]:
    """Flatten score sections into the scalar names used as keys of `baseline` and `ci`.

    Keys: word_share_top1, opening_top1_share, distinct_per_titled,
          self_sim_<form> (one per form), rhyme_top10pct_share (if `rhyme` is present).
    """
    out: dict[str, float] = {}
    if "word_share" in sections:
        top = sections["word_share"]["top"]
        out["word_share_top1"] = top[0]["share"] if top else 0.0
    if "openings" in sections:
        out["opening_top1_share"] = sections["openings"]["top1_share"]
    if "titles" in sections:
        out["distinct_per_titled"] = sections["titles"]["distinct_per_titled"]
    if "self_similarity" in sections:
        for form, v in sections["self_similarity"]["by_form"].items():
            out[f"self_sim_{form}"] = v
    if "rhyme" in sections:
        out["rhyme_top10pct_share"] = sections["rhyme"]["top10pct_share"]
    return out
