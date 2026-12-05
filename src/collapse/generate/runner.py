"""Resumable generation loop. Owner: Task 2."""

from __future__ import annotations

from collapse import DEFAULT_SEED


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
    raise NotImplementedError("Task 2: run_model")
