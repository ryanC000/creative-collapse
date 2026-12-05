"""Step 2 end to end: generate, validate, checkpoint, check and freeze the prompt set.

Designed so one command finishes the job, however many times it has to be started:

* every accepted (or finally failed) pair is appended to `progress.jsonl` the moment it is
  done, so a crash or Ctrl-C loses nothing and a rerun only does the pairs still missing;
* API errors are retried with backoff; a persistent outage aborts the run (rerun resumes);
* a prompt that fails validation, or duplicates an accepted one, is regenerated up to
  `max_attempts` times; pairs that still fail are retried on the next run, or hand-fixed
  in `overrides.yaml` (pair_id: prompt text), which always wins;
* the frozen files are written only when every check passes, and never overwritten
  without `force` (which rewrites them from progress + overrides; it does not re-roll).
  To re-roll from scratch, delete progress.jsonl.

Owner: Task 1.
"""

from __future__ import annotations

import random
import threading
from collections import Counter
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from tenacity import Retrying, retry_if_not_exception_type, stop_after_attempt, wait_exponential

from collapse import DEFAULT_SEED
from collapse.common.io import append_jsonl, load_yaml, read_jsonl, write_json, write_jsonl
from collapse.common.schemas import Prompt
from collapse.prompts.metaprompt import METAPROMPT, assign_generators, generate_prompt
from collapse.prompts.validate import dedupe, rejection_reason

PROGRESS_FILE = "progress.jsonl"
OVERRIDES_FILE = "overrides.yaml"
SUMMARY_FILE = "summary.json"
OUTPUT_FILES = {"public": "prompts_public.jsonl", "heldout": "prompts_heldout.jsonl"}
HAND_FIXED = "hand-fixed"  # generator_model for prompts taken from overrides.yaml
BALANCE_TOLERANCE = 0.05   # each generator within +-5% of an equal share
API_ATTEMPTS = 3          # on top of the OpenAI client's own 2 retries


class FrozenError(RuntimeError):
    """The frozen prompt files already exist and force was not given."""


# --- small helpers -----------------------------------------------------------------------

def dedupe_key(text: str) -> str:
    """Duplicate check used during generation: case and whitespace don't make a prompt new."""
    return " ".join(text.casefold().split())


def _non_retryable() -> tuple[type[BaseException], ...]:
    """Client errors that a retry cannot fix (bad key, unknown model, bad request)."""
    try:
        import openai
    except ImportError:  # pragma: no cover
        return ()
    return (openai.AuthenticationError, openai.PermissionDeniedError,
            openai.NotFoundError, openai.BadRequestError)


def call_with_retries(fn: Callable[[], str], attempts: int = API_ATTEMPTS,
                      wait_max: float = 60.0) -> str:
    """Call fn, retrying transient errors with exponential backoff; re-raise the last."""
    retrying = Retrying(
        stop=stop_after_attempt(attempts),
        wait=wait_exponential(multiplier=1, min=0 if wait_max == 0 else 1, max=wait_max),
        retry=retry_if_not_exception_type((KeyboardInterrupt, *_non_retryable())),
        reraise=True,
    )
    return retrying(fn)


def prompt_id_for(pair_id: str) -> str:
    """p0001 -> q0001: one prompt per pair, so ids line up."""
    return "q" + pair_id[1:]


# --- state on disk -----------------------------------------------------------------------

def check_not_frozen(out_dir: Path, force: bool = False) -> None:
    existing = [name for name in OUTPUT_FILES.values() if (out_dir / name).exists()]
    if existing and not force:
        raise FrozenError(
            f"{out_dir} already holds a frozen prompt set ({', '.join(existing)}). Every model "
            "under test must see the same prompts, so it is not regenerated. Use --force to "
            "rewrite it from progress + overrides, or delete progress.jsonl too to re-roll."
        )


def load_progress(path: Path, pairs: list[dict]) -> dict[str, dict]:
    """Latest progress record per pair_id, ignoring records whose form/subject no longer
    match the grid (the subject list changed since they were written)."""
    if not path.exists():
        return {}
    by_id = {p["pair_id"]: p for p in pairs}
    latest: dict[str, dict] = {}
    for rec in read_jsonl(path):
        pair = by_id.get(rec.get("pair_id"))
        if pair and rec.get("form") == pair["form"] and rec.get("subject") == pair["subject"]:
            latest[rec["pair_id"]] = rec
    return latest


def load_overrides(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    data = load_yaml(path) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping of pair_id -> prompt text")
    return {str(k): str(v).strip() for k, v in data.items()}


def preflight(generators: list[dict], clients: dict) -> list[str]:
    """One tiny call per generator, in parallel and without our retries, so a wrong URL,
    a missing key or a stopped server fails in seconds, not after a full retry cycle.
    Returns one error line per generator that failed."""
    def ping(gen):
        try:
            clients[gen["name"]].complete("Reply with OK.", temperature=0.0, top_p=1.0,
                                          max_tokens=5, system=None)
            return None
        except Exception as e:  # noqa: BLE001 - report whatever the client raised
            where = gen.get("base_url", "?")
            return f"{gen['name']} ({where}): {type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=max(1, len(generators))) as pool:
        return [err for err in pool.map(ping, generators) if err]


# --- generation --------------------------------------------------------------------------

def generate_valid(
    pair: dict,
    generator: dict,
    client,
    aliases: tuple[str, ...],
    accepted: set[str],
    lock: threading.Lock,
    max_attempts: int = 3,
    api_attempts: int = API_ATTEMPTS,
    api_wait_max: float = 60.0,
) -> dict:
    """Generate until a prompt is valid and new, at most max_attempts times.

    Returns a progress record; status "ok" (prompt_text set) or "failed" (None).
    `accepted` holds dedupe_keys of accepted prompts and is updated under `lock`.
    """
    rejected = []
    for attempt in range(1, max_attempts + 1):
        text = call_with_retries(lambda: generate_prompt(pair, generator, client),
                                 api_attempts, api_wait_max)
        reason = rejection_reason(text, pair["form"], pair["subject"], aliases)
        if reason is None:
            with lock:
                key = dedupe_key(text)
                if key in accepted:
                    reason = "duplicate"
                else:
                    accepted.add(key)
        if reason is None:
            return progress_record(pair, generator, "ok", text, attempt, rejected)
        rejected.append({"reason": reason, "text": text})
    return progress_record(pair, generator, "failed", None, max_attempts, rejected)


def progress_record(pair, generator, status, text, attempts, rejected) -> dict:
    return {
        "pair_id": pair["pair_id"], "form": pair["form"], "subject": pair["subject"],
        "generator_model": generator["name"], "status": status, "prompt_text": text,
        "attempts": attempts, "rejected": rejected,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def run_pending(
    jobs: list[tuple[dict, dict]],
    clients: dict,
    aliases: dict[str, tuple[str, ...]],
    accepted: set[str],
    progress_path: Path,
    workers: int = 4,
    max_attempts: int = 3,
    api_attempts: int = API_ATTEMPTS,
    api_wait_max: float = 60.0,
    on_done: Callable[[dict], None] | None = None,
) -> list[dict]:
    """Run (pair, generator) jobs on a thread pool, appending each result to progress.

    If a job raises (API down after retries), pending jobs are cancelled, finished ones
    stay recorded, and the exception propagates.
    """
    lock, write_lock = threading.Lock(), threading.Lock()
    results: list[dict] = []

    def job(pair, gen):
        rec = generate_valid(pair, gen, clients[gen["name"]], aliases[pair["form"]], accepted,
                             lock, max_attempts, api_attempts, api_wait_max)
        with write_lock:
            append_jsonl(progress_path, rec)
            results.append(rec)
            if on_done:
                on_done(rec)
        return rec

    pool = ThreadPoolExecutor(max_workers=max(1, workers))
    try:
        futures = [pool.submit(job, pair, gen) for pair, gen in jobs]
        done, _ = wait(futures, return_when=FIRST_EXCEPTION)
        for f in done:
            if f.exception() is not None:
                raise f.exception()
    except BaseException:
        pool.shutdown(wait=True, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    return results


# --- assembling, checking, freezing ------------------------------------------------------

def assemble(
    pairs: list[dict],
    split_of: dict[str, str],
    progress: dict[str, dict],
    overrides: dict[str, str],
) -> tuple[list[dict], list[dict]]:
    """Build format-1 records in pair order: override > ok progress record.

    Returns (prompts, missing_pairs).
    """
    prompts, missing = [], []
    for pair in pairs:
        pid = pair["pair_id"]
        if pid in overrides:
            text, gen = overrides[pid], HAND_FIXED
        elif progress.get(pid, {}).get("status") == "ok":
            text, gen = progress[pid]["prompt_text"], progress[pid]["generator_model"]
        else:
            missing.append(pair)
            continue
        prompts.append(Prompt(
            prompt_id=prompt_id_for(pid), pair_id=pid, form=pair["form"],
            subject=pair["subject"], rhyming=pair["rhyming"], generator_model=gen,
            prompt_text=text, split=split_of[pair["subject"]],
        ).to_dict())
    return prompts, missing


def check_prompt_set(
    prompts: list[dict],
    pairs: list[dict],
    split_of: dict[str, str],
    aliases: dict[str, tuple[str, ...]],
    generator_names: list[str],
    overrides: dict[str, str] | None = None,
) -> list[str]:
    """The handoff's 'done when' checks. Returns a list of problems (empty = freeze)."""
    problems = []
    pair_ids = {p["pair_id"] for p in pairs}
    for pid in sorted(set(overrides or {}) - pair_ids):
        problems.append(f"overrides.yaml names unknown pair {pid}")

    if len(prompts) != len(pairs):
        problems.append(f"{len(prompts)} prompts for {len(pairs)} pairs")
    expected_split = Counter(split_of[p["subject"]] for p in pairs)
    got_split = Counter(p["split"] for p in prompts)
    if got_split != expected_split:
        problems.append(f"split counts {dict(got_split)} != expected {dict(expected_split)}")

    for p in prompts:
        Prompt.from_dict(p)
        reason = rejection_reason(p["prompt_text"], p["form"], p["subject"], aliases[p["form"]])
        if reason:
            problems.append(f"{p['pair_id']} ({p['generator_model']}) invalid: {reason}: "
                            f"{p['prompt_text']!r}")

    if len(dedupe(prompts)) != len(prompts):
        problems.append("exact duplicate prompt texts")
    keys = Counter(dedupe_key(p["prompt_text"]) for p in prompts)
    dupes = [k for k, n in keys.items() if n > 1]
    if dupes:
        problems.append(f"{len(dupes)} prompts duplicated up to case/whitespace: {dupes[:3]}")

    generated = [p for p in prompts if p["generator_model"] != HAND_FIXED]
    if generated and generator_names:
        share = len(generated) / len(generator_names)
        counts = Counter(p["generator_model"] for p in generated)
        for name in generator_names:
            if abs(counts[name] - share) > BALANCE_TOLERANCE * share:
                problems.append(f"generator {name} wrote {counts[name]} prompts; "
                                f"balanced is {share:.0f} +-{BALANCE_TOLERANCE:.0%}")
    return problems


def overlap_with_models_under_test(generators: list[dict], models: list[dict]) -> list[str]:
    """Generators that are also models under test (Step 2.4: exclude or report)."""
    def ids(cfg):
        return {cfg["name"].lower(), str(cfg.get("model_id", cfg["name"])).lower()}
    under_test = set().union(*(ids(m) for m in models)) if models else set()
    return [g["name"] for g in generators if ids(g) & under_test]


def summarize(
    prompts: list[dict],
    progress: dict[str, dict],
    generators: list[dict],
    seed: int,
    overlap: list[str],
    n_examples: int = 5,
) -> dict:
    """Summary for data/prompts/summary.json. Examples come from the public split only,
    so the file can be committed."""
    used = [progress[p["pair_id"]] for p in prompts if p["pair_id"] in progress
            and p["generator_model"] != HAND_FIXED]
    public = [p for p in prompts if p["split"] == "public"]
    examples = random.Random(seed).sample(public, min(n_examples, len(public)))
    return {
        "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": seed,
        "n_prompts": len(prompts),
        "per_split": dict(Counter(p["split"] for p in prompts)),
        "per_form": dict(Counter(p["form"] for p in prompts)),
        "per_generator": dict(Counter(p["generator_model"] for p in prompts)),
        "attempts": dict(sorted(Counter(r["attempts"] for r in used).items())),
        "rejections": dict(Counter(x["reason"] for r in used for x in r["rejected"])),
        "generators_also_under_test": overlap,
        "metaprompt": METAPROMPT,
        "generators": [
            {k: g[k] for k in ("name", "model_id", "temperature", "top_p", "max_tokens") if k in g}
            for g in generators
        ],
        "examples": [{k: p[k] for k in ("prompt_id", "form", "subject", "generator_model",
                                         "prompt_text")} for p in examples],
    }


def freeze(prompts: list[dict], out_dir: Path) -> None:
    for split, name in OUTPUT_FILES.items():
        write_jsonl(out_dir / name, [p for p in prompts if p["split"] == split])


def plan_jobs(
    pairs: list[dict],
    generators: list[dict],
    progress: dict[str, dict],
    overrides: dict[str, str],
    seed: int = DEFAULT_SEED,
    limit: int | None = None,
) -> list[tuple[dict, dict]]:
    """(pair, generator) jobs still to run: pairs without an ok record or an override.

    The assignment is computed over the whole grid, so a resumed run gives every pair the
    same generator it would have had in an uninterrupted run.
    """
    pending = [
        (pair, gen) for pair, gen in assign_generators(pairs, generators, seed=seed)
        if pair["pair_id"] not in overrides
        and progress.get(pair["pair_id"], {}).get("status") != "ok"
    ]
    return pending[:limit] if limit is not None else pending
