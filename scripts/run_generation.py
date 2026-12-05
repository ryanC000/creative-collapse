"""Stage 2 (Task 2): generate one poem per prompt for each model under test.

    python scripts/run_generation.py --prompts data/fixtures/prompts_sample.jsonl
    python scripts/run_generation.py --prompts data/prompts/prompts_public.jsonl \
        data/prompts/prompts_heldout.jsonl --models llama-3.1-8b-instruct

Resumable: re-running skips prompt_ids already in data/generations/{model}.jsonl.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from collapse import DEFAULT_SEED
from collapse.common.io import load_yaml, read_jsonl
from collapse.generate.runner import run_model


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config/models.yaml")
    ap.add_argument("--prompts", nargs="+", default=["data/fixtures/prompts_sample.jsonl"])
    ap.add_argument("--out", default="data/generations", help="output directory")
    ap.add_argument("--models", nargs="*", help="subset of model names (default: all)")
    ap.add_argument("--limit", type=int, help="only the first N prompts (smoke test)")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    prompts = [p for path in args.prompts for p in read_jsonl(path)]
    if args.limit:
        prompts = prompts[: args.limit]

    for model in cfg["models"]:
        if args.models and model["name"] not in args.models:
            continue
        model_cfg = {"max_tokens": cfg.get("max_tokens", 600),
                     "system_prompt": cfg.get("system_prompt"), **model}
        out_path = Path(args.out) / f"{model['name']}.jsonl"
        print(f"[{model['name']}] {len(prompts)} prompts -> {out_path}")
        run_model(model_cfg, prompts, str(out_path), seed=args.seed)


if __name__ == "__main__":
    main()
