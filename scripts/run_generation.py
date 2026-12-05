"""Stage 2 (Task 2): generate one poem per prompt for each model under test.

    python scripts/run_generation.py --prompts data/fixtures/prompts_sample.jsonl
    python scripts/run_generation.py --prompts data/prompts/prompts_public.jsonl \
        data/prompts/prompts_heldout.jsonl --models llama-3.1-8b-instruct

Resumable: re-running skips prompt_ids already in data/generations/{model}.jsonl.
"""

from __future__ import annotations

import argparse
import os
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from collapse import DEFAULT_SEED
from collapse.common.io import load_yaml, read_jsonl
from collapse.generate.runner import run_model
from collapse.generate.scheduling import run_models
from collapse.common.schemas import Prompt


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config/models.yaml")
    ap.add_argument("--prompts", nargs="+", default=["data/fixtures/prompts_sample.jsonl"])
    ap.add_argument("--out", default="data/generations", help="output directory")
    ap.add_argument("--models", nargs="*", help="subset of model names (default: all)")
    ap.add_argument("--limit", type=int, help="only the first N prompts (smoke test)")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--benchmark", action="store_true", help="require frozen 800 public + 200 held-out prompts")
    ap.add_argument("--check-only", action="store_true", help="validate inputs/config/keys without API calls")
    ap.add_argument("--workers", type=int, default=1,
                    help="concurrent hosted models; local models use a separate single worker")
    ap.add_argument("--concurrency", type=int, default=1,
                    help="requests in flight per hosted model (each request is independent)")
    ap.add_argument("--local-concurrency", type=int, default=1,
                    help="requests in flight per local model (Ollama/vLLM must allow parallel requests)")
    args = ap.parse_args()
    if args.workers < 1:
        ap.error("--workers must be positive")
    if args.concurrency < 1 or args.local_concurrency < 1:
        ap.error("--concurrency and --local-concurrency must be positive")

    cfg = load_yaml(args.config)
    missing = [path for path in args.prompts if not Path(path).is_file()]
    if missing:
        ap.error("Missing prompt file(s): " + ", ".join(missing))
    prompts = [p for path in args.prompts for p in read_jsonl(path)]
    for prompt in prompts:
        Prompt.from_dict(prompt)
    if len({p["prompt_id"] for p in prompts}) != len(prompts):
        ap.error("Duplicate prompt_id values in input")
    if args.benchmark:
        if args.limit is not None:
            ap.error("--benchmark cannot be used with --limit")
        if (len(prompts) != 1000 or len({p["pair_id"] for p in prompts}) != 1000
                or Counter(p["split"] for p in prompts) != {"public": 800, "heldout": 200}
                or len(Counter(p["form"] for p in prompts)) != 10
                or set(Counter(p["form"] for p in prompts).values()) != {100}):
            ap.error("Benchmark requires 1000 unique pairs, 800 public + 200 heldout, 100 per form")
    if args.limit:
        prompts = prompts[: args.limit]

    known = {m["name"] for m in cfg["models"]}
    if len(known) != len(cfg["models"]):
        ap.error("Model names must be unique (each worker needs its own output file)")
    if args.models and set(args.models) - known:
        ap.error("Unknown model(s): " + ", ".join(sorted(set(args.models) - known)))
    models = [m for m in cfg["models"] if not args.models or m["name"] in args.models]
    for model in models:
        if urlparse(model["base_url"]).hostname not in ("localhost", "127.0.0.1", "::1"):
            key_env = model.get("api_key_env", "OPENAI_API_KEY")
            if not os.environ.get(key_env):
                ap.error(f"Missing environment variable {key_env} for {model['name']}")
    print(f"Preflight passed: {len(prompts)} prompts, {len(models)} models", flush=True)
    if args.check_only:
        return
    def generate(model, stop_event):
        if stop_event.is_set():
            return False
        model_cfg = {"max_tokens": cfg.get("max_tokens", 600),
                     "system_prompt": cfg.get("system_prompt"), **model}
        out_path = Path(args.out) / f"{model['name']}.jsonl"
        print(f"[{model['name']}] {len(prompts)} prompts -> {out_path}")
        local = urlparse(model["base_url"]).hostname in ("localhost", "127.0.0.1", "::1")
        run_model(model_cfg, prompts, str(out_path), seed=args.seed, stop_event=stop_event,
                  concurrency=args.local_concurrency if local else args.concurrency)
        if stop_event.is_set():
            print(f"[{model['name']}] stopped; saved rows will resume next time", flush=True)
            return False
        passed = True
        if args.benchmark:
            rows = read_jsonl(out_path)
            ok = sum(r["status"] == "ok" for r in rows)
            if (len(rows) != 1000 or {r["prompt_id"] for r in rows}
                    != {p["prompt_id"] for p in prompts} or ok < 970):
                passed = False
            print(f"[{model['name']}] final: {ok}/{len(rows)} ok; "
                  f"missing titles: {sum(r['title'] is None for r in rows)}", flush=True)
        return passed

    try:
        results = run_models(models, generate, hosted_workers=args.workers)
    except KeyboardInterrupt:
        ap.exit(130, "Stopped; saved rows will be skipped when resumed.\n")
    failed_quality = [name for name, passed in results.items() if not passed]
    if failed_quality:
        ap.exit(1, "Benchmark quality threshold not met: " + ", ".join(failed_quality) + "\n")


if __name__ == "__main__":
    main()
