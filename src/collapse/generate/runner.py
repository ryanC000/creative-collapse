"""Resumable generation loop. Owner: Task 2."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from tenacity import Retrying, stop_after_attempt, wait_exponential

from collapse import DEFAULT_SEED
from collapse.common.io import append_jsonl, read_jsonl, write_jsonl
from collapse.common.schemas import Generation, Prompt
from collapse.generate.adapters import ChatClient
from collapse.generate.parse import classify, clean_body, split_title

logger = logging.getLogger(__name__)


def run_model(
    model_cfg: dict,
    prompts: list[dict],
    out_path: str,
    seed: int = DEFAULT_SEED,
    client=None,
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
    done = {row["prompt_id"] for row in existing}
    temperature = model_cfg["temperature"]
    top_p = model_cfg["top_p"]
    max_tokens = model_cfg.get("max_tokens", 600)

    for prompt in prompts:
        if prompt["prompt_id"] in done:
            continue
        Prompt.from_dict(prompt)
        if client is None:
            client = ChatClient.from_config(model_cfg)
        raw, title, body, status = "", None, "", "error"
        for attempt in range(2):
            try:
                for retry in Retrying(stop=stop_after_attempt(3),
                                      wait=wait_exponential(multiplier=1, max=8), reraise=True):
                    with retry:
                        result = client.complete(
                            prompt["prompt_text"], temperature, top_p,
                            max_tokens * (attempt + 1), model_cfg.get("system_prompt"),
                        )
            except Exception:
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
        )
        append_jsonl(path, record.to_dict())
        done.add(prompt["prompt_id"])
