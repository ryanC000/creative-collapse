"""Resumable generation loop. Owner: Task 2."""

from __future__ import annotations

import logging
import hashlib
import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from tenacity import Retrying, wait_exponential

from collapse import DEFAULT_SEED
from collapse.common.io import append_jsonl, read_jsonl, write_jsonl, read_json, write_json
from collapse.common.schemas import Generation, Prompt
from collapse.generate.adapters import ChatClient
from collapse.generate.parse import classify, clean_body, split_title

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

logger = logging.getLogger(__name__)
RATE_LIMIT_ATTEMPTS = 8  # 429s clear once the provider's per-minute window resets


def _stop_retrying(retry_state) -> bool:
    """Stop after 3 attempts, or 8 when the provider is rate limiting (HTTP 429)."""
    exc = retry_state.outcome.exception() if retry_state.outcome else None
    limit = RATE_LIMIT_ATTEMPTS if getattr(exc, "status_code", None) == 429 else 3
    return retry_state.attempt_number >= limit


def _try_lock(lock) -> bool:
    """Take an exclusive, non-blocking lock on an open file; False if another process holds it."""
    if fcntl is not None:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True
    lock.seek(0)
    try:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        return False
    return True


def _unlock(lock) -> None:
    if fcntl is not None:
        fcntl.flock(lock, fcntl.LOCK_UN)
    else:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def run_model(
    model_cfg: dict,
    prompts: list[dict],
    out_path: str,
    seed: int = DEFAULT_SEED,
    client=None,
    stop_event=None,
    concurrency: int = 1,
) -> None:
    """Lock this model's output so concurrent launches cannot duplicate requests."""
    path = Path(out_path)
    lock_path = path.parent / ".runs" / f"{path.stem}.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+") as lock:
        if not _try_lock(lock):
            raise RuntimeError(f"Another worker owns {path}")
        try:
            _run_model(model_cfg, prompts, out_path, seed, client, stop_event, concurrency)
        finally:
            _unlock(lock)


def _run_model(
    model_cfg: dict,
    prompts: list[dict],
    out_path: str,
    seed: int = DEFAULT_SEED,
    client=None,
    stop_event=None,
    concurrency: int = 1,
) -> None:
    """Generate one poem per prompt and append format-2 records to `out_path`.

    model_cfg: one entry of config/models.yaml, with the file's top-level `max_tokens` and
        `system_prompt` merged in by scripts/run_generation.py.
    client: anything with .complete(prompt, temperature, top_p, max_tokens, system)
        returning adapters.Completion. None -> ChatClient.from_config(model_cfg).
        (Tests pass a fake client here.)

    Requirements:
    * resume: skip prompt_ids already present in out_path (collapse.common.io.read_jsonl)
    * retry API errors with tenacity; after the final failure write a row with status "error"
    * append each record as soon as it exists (collapse.common.io.append_jsonl)
    * every row records model name, temperature, top_p and a UTC timestamp
    * use schemas.Generation(...).to_dict() so rows always match format 2
    """
    # Seed is reserved by the shared interface; endpoint sampling defaults are preserved.
    path = Path(out_path)
    existing = read_jsonl(path) if path.exists() else []
    if path.exists():
        text = path.read_text(encoding="utf-8")
        # Repair a crash mid-append before writing another row.
        if (text and not text.endswith("\n")) or len(text.splitlines()) != len(existing):
            write_jsonl(path, existing)
    # API errors (rate limits, outages) are not the model's answer: drop them so a resume
    # requests those prompts again. empty/truncated rows already had their one re-run.
    if any(row["status"] == "error" for row in existing):
        existing = [row for row in existing if row["status"] != "error"]
        write_jsonl(path, existing)
    done = {row["prompt_id"] for row in existing}
    temperature = model_cfg["temperature"]
    top_p = model_cfg["top_p"]
    max_tokens = model_cfg.get("max_tokens", 600)
    # Sidecars live below a subdirectory so score.py's *.jsonl scan sees poems only.
    log_dir = path.parent / ".runs"
    log_path = log_dir / f"{path.stem}.attempts.jsonl"
    manifest_path = log_dir / f"{path.stem}.manifest.json"
    manifest = {
        "model_config": model_cfg,
        "prompt_hashes": {p["prompt_id"]: hashlib.sha256(json.dumps(
            p, sort_keys=True, ensure_ascii=False).encode()).hexdigest() for p in prompts},
        "n_prompts": len(prompts),
    }
    if manifest_path.exists():
        previous = read_json(manifest_path)
        changed = previous["model_config"] != model_cfg or any(
            fingerprint != manifest["prompt_hashes"].get(pid, fingerprint)
            for pid, fingerprint in previous["prompt_hashes"].items())
        if changed:
            raise ValueError(f"Run settings or prompts changed for {path}; use a new output directory")
        manifest["prompt_hashes"] = {**previous["prompt_hashes"], **manifest["prompt_hashes"]}
    write_json(manifest_path, manifest)
    attempts = read_jsonl(log_path) if log_path.exists() else []
    for event in attempts:
        # Older runs could flush this record from finally during KeyboardInterrupt
        # before a response or error status had been assigned.
        if "status" not in event:
            event.update(status="interrupted", status_inferred=True)
    if log_path.exists():
        write_jsonl(log_path, attempts)  # repair a partial last attempt after a crash
    records = {row["prompt_id"]: row for row in existing}

    def summarize() -> None:
        rows = list(records.values())
        counts = dict(Counter(row["status"] for row in rows))
        write_json(log_dir / f"{path.stem}.summary.json", {
            "model": model_cfg["name"], "expected": len(prompts), "n_rows": len(rows),
            "statuses": counts, "ok_rate": counts.get("ok", 0) / len(rows) if rows else 0,
            "missing_titles": sum(row["title"] is None for row in rows),
            "missing_titles_ok": sum(row["title"] is None and row["status"] == "ok" for row in rows),
            "api_attempts": len(attempts),
            "api_failures": sum(a.get("status") == "error" for a in attempts),
            "interrupted_attempts": sum(a.get("status") == "interrupted" for a in attempts),
            "request_seconds": sum(a["elapsed_seconds"] for a in attempts),
            "reported_tokens": {key: sum(a.get(key) or 0 for a in attempts)
                                for key in ("prompt_tokens", "completion_tokens", "total_tokens")},
            "attempts_without_usage": sum(a.get("total_tokens") is None for a in attempts),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })

    summarize()

    # Each request is stateless (system prompt + one prompt), so running several at once
    # yields the same independent samples; only the row order in the file changes.
    lock = threading.Lock()
    halt = threading.Event()
    pending, queued = [], set()
    for prompt in prompts:
        if prompt["prompt_id"] in done or prompt["prompt_id"] in queued:
            continue
        Prompt.from_dict(prompt)
        queued.add(prompt["prompt_id"])
        pending.append(prompt)
    if pending and client is None:
        client = ChatClient.from_config(model_cfg)

    def stopped() -> bool:
        return halt.is_set() or (stop_event is not None and stop_event.is_set())

    def generate(prompt: dict) -> None:
        if stopped():
            return
        raw, title, body, status = "", None, "", "error"
        for attempt in range(2):
            try:
                for retry in Retrying(stop=_stop_retrying,
                                      wait=wait_exponential(multiplier=1, max=30), reraise=True):
                    with retry:
                        started = perf_counter()
                        event = {"prompt_id": prompt["prompt_id"], "model": model_cfg["name"],
                                 "generation_attempt": attempt + 1,
                                 "api_attempt": retry.retry_state.attempt_number,
                                 "max_tokens": max_tokens * (attempt + 1),
                                 "status": "interrupted",
                                 "timestamp": datetime.now(timezone.utc).isoformat()}
                        try:
                            result = client.complete(
                                prompt["prompt_text"], temperature, top_p,
                                max_tokens * (attempt + 1), model_cfg.get("system_prompt"),
                            )
                            event.update({key: getattr(result, key, None) for key in (
                                "prompt_tokens", "completion_tokens", "total_tokens", "provider",
                                "response_model", "response_id", "finish_reason")})
                            _, parsed_body = split_title(clean_body(result.text))
                            event["status"] = classify(result.text, parsed_body, result.finish_reason)
                        except Exception as exc:
                            # Log type and status only: exception text may echo request data.
                            event.update(status="error", error_type=type(exc).__name__,
                                         http_status=getattr(exc, "status_code", None))
                            raise
                        finally:
                            event["elapsed_seconds"] = perf_counter() - started
                            with lock:
                                append_jsonl(log_path, event)
                                attempts.append(event)
            except Exception as exc:
                if getattr(exc, "status_code", None) in (401, 402, 403):
                    halt.set()  # stop the other workers from repeating the same failure
                    with lock:
                        summarize()
                    raise RuntimeError("Authentication, credits or access failed; stopping the run") from exc
                logger.exception("Generation failed: model=%s prompt=%s",
                                 model_cfg["name"], prompt["prompt_id"])
                status = "error"
                break
            raw = result.text
            title, body = split_title(clean_body(raw))
            status = classify(raw, body, result.finish_reason)
            if status == "ok":
                break

        record = Generation(
            **{key: prompt[key] for key in ("prompt_id", "pair_id", "form", "subject", "rhyming")},
            model=model_cfg["name"], temperature=temperature, top_p=top_p,
            title=title, poem=body, raw_output=raw, status=status,
            timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        ).to_dict()
        with lock:
            append_jsonl(path, record)
            records[prompt["prompt_id"]] = record
            done.add(prompt["prompt_id"])
            summarize()
            print(f"[{model_cfg['name']}] {len(records)}/{len(prompts)} "
                  f"prompt={prompt['prompt_id']} status={status}", flush=True)

    if concurrency <= 1:
        for prompt in pending:
            if stopped():
                break
            generate(prompt)
        return
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(generate, prompt) for prompt in pending]
        try:
            for future in as_completed(futures):
                future.result()
        except BaseException:
            halt.set()
            for future in futures:
                future.cancel()
            raise
