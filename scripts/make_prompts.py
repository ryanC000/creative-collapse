"""Stage 1 (Task 1): build the frozen prompt set.

    python scripts/make_prompts.py --config config --out data/prompts
    python scripts/make_prompts.py --dry-run        # grid + split only, no API calls

Writes prompts_public.jsonl and prompts_heldout.jsonl (format 1). Owner may restructure.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from collapse import DEFAULT_SEED
from collapse.common.io import load_yaml, write_jsonl
from collapse.common.schemas import Prompt
from collapse.generate.adapters import ChatClient
from collapse.prompts.grid import build_grid, load_forms, load_subjects, split_subjects
from collapse.prompts.metaprompt import assign_generators, generate_prompt
from collapse.prompts.validate import dedupe, is_valid

MAX_ATTEMPTS = 3


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config", help="directory with forms/subjects/generators.yaml")
    ap.add_argument("--out", default="data/prompts")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--dry-run", action="store_true", help="build the grid and split, then stop")
    args = ap.parse_args()

    cfg = Path(args.config)
    forms = load_forms(cfg / "forms.yaml")
    subjects = load_subjects(cfg / "subjects.yaml")
    public_subj, heldout_subj = split_subjects(subjects, seed=args.seed)
    split_of = {s: "public" for s in public_subj} | {s: "heldout" for s in heldout_subj}
    pairs = build_grid(forms, subjects)
    print(f"{len(forms)} forms x {len(subjects)} subjects = {len(pairs)} pairs "
          f"({len(public_subj)} public / {len(heldout_subj)} held-out subjects)")
    if args.dry_run:
        return

    gen_cfg = load_yaml(cfg / "generators.yaml")
    # Top-level sampling settings are defaults; a generator entry may override them.
    defaults = {k: gen_cfg[k] for k in ("temperature", "top_p", "max_tokens") if k in gen_cfg}
    gen_cfg["generators"] = [defaults | g for g in gen_cfg["generators"]]
    clients = {g["name"]: ChatClient.from_config(g) for g in gen_cfg["generators"]}
    aliases = {f["name"]: tuple(f.get("aliases", [])) for f in forms}

    prompts, failed = [], []
    for i, (pair, gen) in enumerate(assign_generators(pairs, gen_cfg["generators"], seed=args.seed), 1):
        text = None
        for _ in range(MAX_ATTEMPTS):
            candidate = generate_prompt(pair, gen, clients[gen["name"]])
            if is_valid(candidate, pair["form"], pair["subject"], aliases[pair["form"]]):
                text = candidate
                break
        if text is None:
            failed.append(pair["pair_id"])  # log, then hand-fix
            continue
        prompts.append(Prompt(
            prompt_id=f"q{i:04d}", pair_id=pair["pair_id"], form=pair["form"],
            subject=pair["subject"], rhyming=pair["rhyming"], generator_model=gen["name"],
            prompt_text=text, split=split_of[pair["subject"]],
        ).to_dict())

    prompts = dedupe(prompts)
    out = Path(args.out)
    write_jsonl(out / "prompts_public.jsonl", [p for p in prompts if p["split"] == "public"])
    write_jsonl(out / "prompts_heldout.jsonl", [p for p in prompts if p["split"] == "heldout"])

    print(f"wrote {len(prompts)} prompts; {len(failed)} pairs failed validation: {failed}")
    print("per form:", dict(Counter(p["form"] for p in prompts)))
    print("per generator:", dict(Counter(p["generator_model"] for p in prompts)))


if __name__ == "__main__":
    main()
