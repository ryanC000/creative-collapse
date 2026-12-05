# Poetry Collapse Benchmark

Measures how homogeneous ("collapsed") a model's poems are, using transparent lexical
counts. Method after Jacob Matthews's poetry-generation study (presented Nov 10, 2026,
Cornell FREN 3526). **Scope:** this measures collapse, not creativity.

The full plan, data contracts and per-task specs are in
[the hackathon handoff doc](Poetry%20Collapse%20Benchmark%20Hackathon%20Handoff.md). Read your task's section there first.

## Setup (Python 3.11+)

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

On a fresh checkout, `pytest` passes the shared-code tests and **skips** every test for
an unimplemented function ("not implemented yet"). When you implement a function, its
tests start running automatically. Make them pass before you merge.

## Who owns what

| Task | Owner | Your code | Your config | Your tests |
| --- | --- | --- | --- | --- |
| 1 Prompt pipeline | ___ | `src/collapse/prompts/` | `config/forms.yaml`, `subjects.yaml`, `generators.yaml` | `tests/test_grid.py`, `test_validate.py` |
| 2 Generation runner | ___ | `src/collapse/generate/` | `config/models.yaml` | `tests/test_parse.py` |
| 3 Metrics 1–5 | ___ | `src/collapse/metrics/` | — | `tests/test_metrics.py` |
| 4 Rhyme, baseline, bootstrap, report | ___ | `src/collapse/rhyme/`, `baseline/`, `report/` | — | `tests/test_rhyme_baseline.py` |
| Shared | everyone | `src/collapse/common/` | — | `tests/test_common.py` |

Every stub raises `NotImplementedError` and has a docstring with the exact behaviour
its tests expect. Signatures follow the handoff doc. If you need to change one that
another task calls, tell the team.

**Already implemented** (so nobody waits on these):

- `common/`: `schemas.py` (record dataclasses + strict validation), `io.py`
  (JSONL / JSON / YAML, crash-safe append, `update_json` for merging score sections),
  `text.py` (`normalize`, `tokenize`, `body_lines`, `content_words`, `STOPWORDS`).
- `generate/adapters.py`: `ChatClient` for any OpenAI-compatible endpoint (vLLM,
  Ollama, hosted). Task 1 needs it too. It returns a `Completion(text, finish_reason)`
  so `classify()` can detect truncation. Task 2 owns it and can harden it.
- `rhyme/rhyme.py`: `rhyme_parts()` and `rhymes()`, as written in the doc.
- `metrics/__init__.py`: `compute_all(records)`, which combines Task 3's functions
  for Task 4's bootstrap.
- `report/bootstrap.py`: `headline_scalars()`, which defines the key names used in
  the `baseline` and `ci` sections.

## Pipeline: one command per stage

```bash
python scripts/make_prompts.py   --config config --out data/prompts          # Task 1 (--dry-run: no API calls)
python scripts/run_generation.py --prompts data/fixtures/prompts_sample.jsonl # Task 2 (resumable)
python scripts/score.py          --generations data/generations --out data/scores  # Tasks 3 + 4
python scripts/build_report.py   --scores data/scores --out reports/report.md      # Task 4
```

`make_prompts.py` is safe to rerun: it checkpoints to `data/prompts/progress.jsonl`, resumes after a crash, and
freezes the prompt files only when all 1,000 prompts pass the checks. Pairs that keep failing validation
can be hand-fixed in `data/prompts/overrides.yaml` (`pair_id: prompt text`). Once frozen, it won't
regenerate without `--force`. Try the generators first with `--limit 10`. Prompts written
outside the script (e.g. by Claude Code subagents) go in with `scripts/import_prompts.py`,
which applies the same checks; `make_prompts.py` then freezes them.

`score.py --only metrics` / `--only rhyme baseline ci` runs one task's sections.
Sections that aren't implemented yet print `skipped` instead of crashing. To develop on
the fixture: `python scripts/score.py --generations data/fixtures/generations_sample.jsonl`.

## Data contracts

Three formats connect the tasks (full spec in the handoff doc). Changing one needs a
message to all four people **and** a fixture update.

1. **Prompts**: `data/prompts/prompts_{public,heldout}.jsonl` → `schemas.Prompt`
2. **Generations**: `data/generations/{model}.jsonl` → `schemas.Generation`
3. **Scores**: `data/scores/{model}.metrics.json`. Task 3 writes
   `word_share, openings, titles, self_similarity, vocab`. Task 4 writes `rhyme, baseline, ci`.

**Fixtures** (`data/fixtures/`) are small starter files (8 prompts and 8 poems, one
truncated) with planted repeats: the opening "in the hush", the title "The Weight of
Light" (×2), the light/night rhyme, and the word "light". Task 1 expands
`prompts_sample.jsonl` to 20 prompts. Task 2 expands `generations_sample.jsonl` to
about 60 poems. Keep the planted repeats.

## Conventions

- Every random step takes `seed` (default `collapse.DEFAULT_SEED = 42`).
- Every script takes `--config` and `--out`.
- **Never commit** `data/generations/` or `prompts_heldout.jsonl` (already in
  `.gitignore`), per the original study's release policy. API keys go in environment
  variables named by `api_key_env` in the configs, never in files.
- One branch per task (`task1-prompts`, `task2-generation`, `task3-metrics`,
  `task4-report`). Merge to `main` only with `pytest` passing.
- 10-minute stand-up at each checkpoint (M0–M4 in the handoff doc).
