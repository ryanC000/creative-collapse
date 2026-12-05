"""Stage 1 alternative (Task 1): import prompts written outside make_prompts.py.

    python scripts/import_prompts.py --generator claude-haiku-subagent batch_*.out.jsonl
    python scripts/make_prompts.py        # checks everything and freezes the set

Use this when the generator is not an API make_prompts.py can call, e.g. Claude Code
subagents that were given the meta-prompt and a batch of pairs. Each input line is
{"pair_id": "p0001", "prompt_text": "..."}. Every prompt goes through the same cleanup,
validation and duplicate checks as make_prompts.py and is recorded in
data/prompts/progress.jsonl under --generator, which must match the generator name in
config/generators.yaml. Pairs already accepted are never replaced. Invalid prompts are
recorded as failed with their reason; fix them by importing a corrected file, or by
hand-fixing in data/prompts/overrides.yaml.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from collapse.common.io import append_jsonl, read_jsonl
from collapse.prompts import pipeline as pl
from collapse.prompts.grid import build_grid, load_forms, load_subjects
from collapse.prompts.metaprompt import clean_request
from collapse.prompts.validate import rejection_reason


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="JSONL files of {pair_id, prompt_text}")
    ap.add_argument("--generator", required=True, help="generator_model to record on each prompt")
    ap.add_argument("--config", default="config")
    ap.add_argument("--out", default="data/prompts")
    args = ap.parse_args()

    cfg, out = Path(args.config), Path(args.out)
    forms = load_forms(cfg / "forms.yaml")
    pairs = build_grid(forms, load_subjects(cfg / "subjects.yaml"))
    by_id = {p["pair_id"]: p for p in pairs}
    aliases = {f["name"]: tuple(f["aliases"]) for f in forms}

    progress_path = out / pl.PROGRESS_FILE
    progress = pl.load_progress(progress_path, pairs)
    overrides = pl.load_overrides(out / pl.OVERRIDES_FILE)
    done = {pid for pid, r in progress.items() if r["status"] == "ok"} | set(overrides)
    accepted = {pl.dedupe_key(progress[pid]["prompt_text"]) for pid in done if pid in progress}
    accepted |= {pl.dedupe_key(t) for t in overrides.values()}

    generator = {"name": args.generator}
    n_ok, skipped, unknown, failed = 0, 0, [], []
    for path in args.files:
        for row in read_jsonl(path):
            pair = by_id.get(row.get("pair_id"))
            if pair is None:
                unknown.append(row.get("pair_id"))
                continue
            if pair["pair_id"] in done:
                skipped += 1
                continue
            text = clean_request(str(row.get("prompt_text", "")))
            reason = rejection_reason(text, pair["form"], pair["subject"], aliases[pair["form"]])
            if reason is None and pl.dedupe_key(text) in accepted:
                reason = "duplicate"
            if reason is None:
                accepted.add(pl.dedupe_key(text))
                done.add(pair["pair_id"])
                append_jsonl(progress_path, pl.progress_record(pair, generator, "ok", text, 1, []))
                n_ok += 1
            else:
                append_jsonl(progress_path, pl.progress_record(
                    pair, generator, "failed", None, 1, [{"reason": reason, "text": text}]))
                failed.append((pair, reason, text))

    missing = [p for p in pairs if p["pair_id"] not in done]
    print(f"imported {n_ok} prompts; skipped {skipped} already done; "
          f"{len(failed)} invalid; {len(unknown)} unknown pair_ids")
    if failed:
        print("invalid by reason:", dict(Counter(reason for _, reason, _ in failed)))
        for pair, reason, text in failed[:15]:
            print(f"  {pair['pair_id']}  {pair['form']} / {pair['subject']}  {reason}: {text!r}")
    if unknown:
        print("unknown pair_ids:", unknown[:15])
    print(f"{len(missing)} of {len(pairs)} pairs still need a prompt"
          + ("" if missing else "; run make_prompts.py to check and freeze"))
    return 0 if not unknown else 1


if __name__ == "__main__":
    sys.exit(main())
