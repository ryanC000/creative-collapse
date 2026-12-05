"""Stage 1 (Task 1): build the frozen prompt set.

    python scripts/make_prompts.py --config config --out data/prompts
    python scripts/make_prompts.py --dry-run          # grid + split only, no API calls
    python scripts/make_prompts.py --limit 10         # try the generators on 10 pairs

One command does the whole stage. It is safe to run again: progress is checkpointed to
data/prompts/progress.jsonl, so a crash or Ctrl-C loses nothing and a rerun only does the
pairs still missing. Pairs that fail validation 3 times are retried on the next run; to
hand-fix one, add `pair_id: prompt text` to data/prompts/overrides.yaml and rerun.

The frozen files (prompts_public.jsonl, prompts_heldout.jsonl) and summary.json are
written only when every check passes, and are never overwritten without --force.
Exit code 0 = frozen (or dry run / trial run), 1 = incomplete or checks failed.
"""

from __future__ import annotations

import argparse
import sys
import threading
from pathlib import Path

from collapse import DEFAULT_SEED
from collapse.common.io import load_yaml, write_json
from collapse.generate.adapters import ChatClient
from collapse.prompts import pipeline as pl
from collapse.prompts.grid import build_grid, load_forms, load_subjects, split_subjects

MAX_ATTEMPTS = 3


def load_generators(cfg_dir: Path) -> list[dict]:
    """generators.yaml entries with the top-level sampling settings merged in as defaults."""
    gen_cfg = load_yaml(cfg_dir / "generators.yaml")
    defaults = {k: gen_cfg[k] for k in ("temperature", "top_p", "max_tokens") if k in gen_cfg}
    return [defaults | g for g in gen_cfg["generators"]]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config", help="directory with forms/subjects/generators.yaml")
    ap.add_argument("--out", default="data/prompts")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--dry-run", action="store_true", help="build the grid and split, then stop")
    ap.add_argument("--limit", type=int, help="generate at most this many pending pairs (trial run)")
    ap.add_argument("--workers", type=int, default=4, help="parallel generator calls")
    ap.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS,
                    help="generations per pair before it counts as failed")
    ap.add_argument("--force", action="store_true",
                    help="rewrite an existing frozen set from progress + overrides (does not re-roll)")
    args = ap.parse_args()

    cfg, out = Path(args.config), Path(args.out)
    forms = load_forms(cfg / "forms.yaml")
    subjects = load_subjects(cfg / "subjects.yaml")
    public_subj, heldout_subj = split_subjects(subjects, seed=args.seed)
    split_of = {s: "public" for s in public_subj} | {s: "heldout" for s in heldout_subj}
    pairs = build_grid(forms, subjects)
    aliases = {f["name"]: tuple(f["aliases"]) for f in forms}
    print(f"{len(forms)} forms x {len(subjects)} subjects = {len(pairs)} pairs "
          f"({len(public_subj)} public / {len(heldout_subj)} held-out subjects)")
    if args.dry_run:
        return 0

    try:
        pl.check_not_frozen(out, force=args.force)
    except pl.FrozenError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    generators = load_generators(cfg)
    models_path = cfg / "models.yaml"
    models = (load_yaml(models_path) or {}).get("models", []) if models_path.exists() else []
    overlap = pl.overlap_with_models_under_test(generators, models)
    if overlap:
        print(f"WARNING: generators also under test (reported in summary): {overlap}")

    progress_path = out / pl.PROGRESS_FILE
    progress = pl.load_progress(progress_path, pairs)
    overrides = pl.load_overrides(out / pl.OVERRIDES_FILE)
    accepted = {pl.dedupe_key(r["prompt_text"]) for r in progress.values() if r["status"] == "ok"}
    accepted |= {pl.dedupe_key(t) for t in overrides.values()}

    jobs = pl.plan_jobs(pairs, generators, progress, overrides, seed=args.seed, limit=args.limit)
    n_done = len(pairs) - len(pl.plan_jobs(pairs, generators, progress, overrides, seed=args.seed))
    print(f"{n_done} pairs already done (progress + overrides); generating {len(jobs)} now")

    if jobs:
        clients = {g["name"]: ChatClient.from_config(g) for g in generators}
        errors = pl.preflight(generators, clients)
        if errors:
            print("error: cannot reach these generators (check config/generators.yaml and "
                  "the api_key_env variables):", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        counter, lock = [0], threading.Lock()

        def report(rec: dict) -> None:
            with lock:
                counter[0] += 1
                if rec["status"] != "ok" or counter[0] % 25 == 0 or counter[0] == len(jobs):
                    note = "" if rec["status"] == "ok" else (
                        f"  FAILED {rec['pair_id']}: {[r['reason'] for r in rec['rejected']]}")
                    print(f"  [{counter[0]}/{len(jobs)}]{note}", flush=True)

        try:
            pl.run_pending(jobs, clients, aliases, accepted, progress_path,
                           workers=args.workers, max_attempts=args.max_attempts, on_done=report)
        except KeyboardInterrupt:
            print("\ninterrupted; progress is saved, rerun to continue", file=sys.stderr)
            return 1
        except Exception as e:  # API still failing after retries
            print(f"\nerror: {type(e).__name__}: {e}\nprogress is saved; fix the cause and "
                  "rerun to continue", file=sys.stderr)
            return 1
        progress = pl.load_progress(progress_path, pairs)

    prompts, missing = pl.assemble(pairs, split_of, progress, overrides)
    if missing:
        if args.limit is not None:
            _print_trial(prompts, progress, jobs)
            print(f"\ntrial run: {len(missing)} pairs still to do; nothing frozen.")
            return 0
        _print_missing(missing, progress)
        return 1

    problems = pl.check_prompt_set(prompts, pairs, split_of, aliases,
                                   [g["name"] for g in generators], overrides)
    if problems:
        print("\nchecks failed, nothing frozen:")
        for p in problems:
            print(f"  - {p}")
        return 1

    pl.freeze(prompts, out)
    summary = pl.summarize(prompts, progress, generators, args.seed, overlap)
    write_json(out / pl.SUMMARY_FILE, summary)
    print(f"\nfrozen {len(prompts)} prompts -> {out / pl.OUTPUT_FILES['public']}, "
          f"{out / pl.OUTPUT_FILES['heldout']}")
    for key in ("per_split", "per_form", "per_generator", "attempts", "rejections"):
        print(f"{key}: {summary[key]}")
    print("examples:")
    for ex in summary["examples"]:
        print(f"  [{ex['form']} / {ex['generator_model']}] {ex['prompt_text']}")
    return 0


def _print_missing(missing: list[dict], progress: dict[str, dict]) -> None:
    print(f"\n{len(missing)} pairs have no valid prompt yet; nothing frozen. Rerun to retry "
          f"them, or hand-fix in overrides.yaml:")
    for pair in missing[:20]:
        rec = progress.get(pair["pair_id"], {})
        last = rec.get("rejected", [{}])[-1] if rec.get("rejected") else {}
        print(f"  {pair['pair_id']}  {pair['form']} / {pair['subject']}  "
              f"last: {last.get('reason')}: {last.get('text')!r}")
    if len(missing) > 20:
        print(f"  ... and {len(missing) - 20} more")


def _print_trial(prompts: list[dict], progress: dict[str, dict], jobs: list) -> None:
    ran = {pair["pair_id"] for pair, _ in jobs}
    for p in prompts:
        if p["pair_id"] in ran:
            rec = progress[p["pair_id"]]
            print(f"  [{p['form']} / {p['generator_model']}, attempts {rec['attempts']}] "
                  f"{p['prompt_text']}")


if __name__ == "__main__":
    sys.exit(main())
