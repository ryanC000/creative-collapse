"""Stage 3 (Tasks 3 and 4): write data/scores/{model}.metrics.json (format 3).

    python scripts/score.py --generations data/generations --out data/scores
    python scripts/score.py --generations data/fixtures/generations_sample.jsonl
    python scripts/score.py --only metrics          # Task 3's sections only
    python scripts/score.py --only metrics rhyme adherence   # Task 3's sections only
    python scripts/score.py --only baseline ci               # Task 4's sections only
    python scripts/score.py --only ci --workers 8            # bootstrap on 8 processes

Pass 1 (per model): metrics / rhyme / adherence (Task 3), baseline / ci (Task 4).
Pass 2 (cross-model): vocab (Task 3).
Sections whose functions are not implemented yet are reported as skipped.
"""

from __future__ import annotations

import argparse
import os
import time
from collections import defaultdict
from pathlib import Path

from collapse import DEFAULT_SEED
from collapse.common.io import read_jsonl, update_json
from collapse.common.schemas import ok_only

STAGES = ("metrics", "rhyme", "adherence", "baseline", "ci", "vocab")


def load_by_model(path: Path) -> dict[str, list[dict]]:
    """A directory of {model}.jsonl files, or one .jsonl file (grouped by its `model` field)."""
    files = sorted(path.glob("*.jsonl")) if path.is_dir() else [path]
    by_model: dict[str, list[dict]] = defaultdict(list)
    for f in files:
        for r in read_jsonl(f):
            by_model[r["model"]].append(r)
    return dict(by_model)


def run_stage(name: str, model: str, fn):
    try:
        start = time.perf_counter()
        result = fn()
        print(f"  [{model}] {name}: ok ({time.perf_counter() - start:.1f}s)")
        return result
    except NotImplementedError as e:
        print(f"  [{model}] {name}: skipped ({e})")
        return None


def per_model(model: str, records: list[dict], out_dir: Path, stages: set[str], seed: int,
              B: int = 1000, workers: int = 1) -> None:
    from collapse.metrics import compute_all
    from collapse.metrics.adherence import adherence_stats
    from collapse.report.bootstrap import bootstrap_cis, headline_scalars
    from collapse.rhyme.rhyme import rhyme_stats
    from collapse.baseline.shuffle import shuffled_corpus

    out = out_dir / f"{model}.metrics.json"
    sections: dict = {"model": model, "n_poems": len(records)}

    if "metrics" in stages:
        sections |= run_stage("metrics", model, lambda: compute_all(records)) or {}
    if "rhyme" in stages:
        rhyme = run_stage("rhyme", model, lambda: rhyme_stats(records))
        if rhyme is not None:
            sections["rhyme"] = rhyme
    if "adherence" in stages:
        sections["adherence"] = run_stage("adherence", model, lambda: adherence_stats(records))
    if stages & {"baseline", "ci"}:
        def scalars(rs: list[dict]) -> dict[str, float]:
            """Every headline number for one set of records, from one compute_all call."""
            return headline_scalars({**compute_all(rs), "rhyme": rhyme_stats(rs)})

    if "baseline" in stages:
        b = run_stage("baseline", model, lambda: scalars(shuffled_corpus(records, seed=seed)))
        if b is not None:
            sections["baseline"] = b
    if "ci" in stages:
        def ci():
            cis = bootstrap_cis(records, scalars, B=B, seed=seed, workers=workers)
            return {name: list(lo_hi) for name, lo_hi in cis.items()}
        c = run_stage("ci", model, ci)
        if c is not None:
            sections["ci"] = c

    update_json(out, {k: v for k, v in sections.items() if v is not None})


def cross_model(by_model: dict[str, list[dict]], out_dir: Path) -> None:
    from collapse.metrics.vocab import overrepresented, top50_overlap

    try:
        overlap = top50_overlap(by_model)
        for model, records in by_model.items():
            others = [r for m, rs in by_model.items() if m != model for r in rs]
            update_json(out_dir / f"{model}.metrics.json", {"vocab": {
                "top50_overlap": overlap.get(model, {}),
                "overrepresented": overrepresented(records, others),
            }})
        print("  [all] vocab: ok")
    except NotImplementedError as e:
        print(f"  [all] vocab: skipped ({e})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--generations", default="data/generations", help="directory or one .jsonl file")
    ap.add_argument("--out", default="data/scores")
    ap.add_argument("--only", nargs="+", choices=STAGES, help="run only these sections")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--B", type=int, default=1000, help="bootstrap resamples for the ci stage")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1,
                    help="processes for the ci stage's resamples (default: all cores; results "
                         "are the same for any value)")
    args = ap.parse_args()

    stages = set(args.only or STAGES)
    out_dir = Path(args.out)
    by_model = {m: ok_only(rs) for m, rs in load_by_model(Path(args.generations)).items()}
    if not by_model:
        raise SystemExit(f"no generation records found in {args.generations}")

    for model, records in by_model.items():
        if not records:
            print(f"  [{model}] no ok rows: skipped")
            continue
        per_model(model, records, out_dir, stages, args.seed, args.B, args.workers)
    if "vocab" in stages:
        cross_model(by_model, out_dir)


if __name__ == "__main__":
    main()
