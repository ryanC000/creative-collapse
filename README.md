# Poetry Collapse Benchmark

Measures how homogeneous ("collapsed") a model's poems are, using transparent lexical
counts. Method after Jacob Matthews's poetry-generation study (presented Nov 10, 2026,
Cornell FREN 3526). **Scope:** this measures collapse, not creativity.

The result is a profile per model: each measure reported on its own, never combined into
a single score.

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
| 3 Measures 1–9, including rhyme | ___ | `src/collapse/metrics/`, `src/collapse/rhyme/` | — | `tests/test_metrics.py`, the rhyme tests in `test_rhyme_baseline.py` |
| 4 Baseline, bootstrap, report | ___ | `src/collapse/baseline/`, `report/` | — | the baseline and bootstrap tests in `tests/test_rhyme_baseline.py` |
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

`score.py` runs these stages in order: `metrics`, `rhyme`, `adherence`, `baseline`, `ci`,
then the cross-model `vocab` pass. Run a subset with `--only`, e.g.
`--only metrics rhyme adherence` (Task 3) or `--only baseline ci` (Task 4). Stages that
aren't implemented yet print `skipped` instead of crashing. To develop on the fixture:
`python scripts/score.py --generations data/fixtures/generations_sample.jsonl --out data/scores`.

## Data contracts

Three formats connect the tasks (full spec in the handoff doc). Changing one needs a
message to all four people **and** a fixture update.

1. **Prompts**: `data/prompts/prompts_{public,heldout}.jsonl` → `schemas.Prompt`
2. **Generations**: `data/generations/{model}.jsonl` → `schemas.Generation`
3. **Scores**: `data/scores/{model}.metrics.json`. Task 3 writes
   `word_share, openings, titles, self_similarity, vocab, phrases, cross_subject, rhyme,
   adherence`. Task 4 writes `baseline, ci`. The new keys `phrases`, `cross_subject` and
   `adherence`, and `rhyme` moving to Task 3, are a contract change that needs everyone's
   sign-off.

**Fixtures** (`data/fixtures/`) are small starter files: `prompts_sample.jsonl` (20
prompts) and `generations_sample.jsonl` (60 poems: 30 prompts × 2 models, 58 `ok`, one
truncated, one empty). Prompts q0001–q0020 match the sample prompts; q0021–q0030 reuse
10 of those subjects in other forms, so each model has 3 poems per form and 10 subjects
in two forms. `fixture-model-a` writes in a collapsed house style, `fixture-model-b` is
varied. Planted repeats: the opening "in the hush" (12 poems), the title "The Weight of
Light" (×2, the only repeated title), light/night rhymes, and the word "light" (top
word, 29 of 58 poems). Keep the planted repeats.

## The measures (Task 3)

All measures use `ok` rows only and the shared preprocessing in `collapse.common.text`.

| Section | File | What it measures |
| --- | --- | --- |
| `word_share` | `metrics/words.py` | Share of poems containing each word (stopwords and words under 3 letters removed); top 20 |
| `openings` | `metrics/openings.py` | First 3 words of each poem; top 10, `top1_share`, and `repeated_share` (share of poems whose opening also opens another poem) |
| `titles` | `metrics/titles.py` | Normalized titles: `n_titled`, `distinct_per_titled`, top 10 |
| `self_similarity` | `metrics/similarity.py` | Mean pairwise Jaccard of content words within each form (2,000 sampled pairs above that) |
| `vocab` | `metrics/vocab.py` | Top-50 word overlap between models; words over-represented in one model |
| `phrases` | `metrics/phrases.py` | 4-word sequences recurring across poems, counted once per poem |
| `cross_subject` | `metrics/cross_subject.py` | Mean Jaccard between poems on *different* subjects (`mean_jaccard`), each poem's subject words removed; same-subject value for contrast |
| `rhyme` | `rhyme/rhyme.py` | Distinct rhyme pairs (capability), share taken by the top 10% of pairs (`top10pct_share`, use), top 10 pairs, dictionary miss rate |
| `adherence` | `metrics/adherence.py` | Did the poem fit its form, and does it name its subject? Reported as a flag |

**Choices worth knowing**

- **Rhyme counting:** each line pairs with at most one earlier line: the nearest one,
  within 4 lines, that rhymes with it. AABB and ABAB give 2 rhymes; a limerick gives 3.
  Repeating a word is not a rhyme. The CMU Pronouncing Dictionary decides what rhymes.
- **Phrases:** n-grams made only of stopwords are dropped, and so are n-grams whose
  content words all come from the poem's own subject, so "a broken umbrella" repeating
  across umbrella poems doesn't count as collapse.
- **Cross-subject similarity** tests the study's central claim, that poems converge
  whatever the prompt asks. If the cross-subject value is close to the same-subject
  value, the subject barely changes what the model writes. Up to 5,000 sampled pairs.
- **No structural measure:** forms differ by design (haiku vs. sonnet), so line and
  stanza counts aren't a fair collapse signal.

**Adherence** is reported next to the profile as a check, since a model that ignores
the prompt can look varied for the wrong reason.

- **Form check:** line count fits the form (haiku 3, tanka 5, limerick 5, sonnet 14,
  villanelle 19, quatrain a multiple of 4, couplets even, ballad 8+, ode 6+, free verse
  3+); haiku and tanka syllables per line within ±1 (lines with words missing from the
  dictionary are skipped); rhyming forms need at least one rhyme per 4 lines.
- **Subject check:** the title or body names at least one content word of the subject
  (plurals folded).
- **Flag:** `true` when either pass rate is below 0.8.

**Open issues**

1. The subject check is too strict: it passed 2 of 7 poems on the old 8-poem fixture,
   because good poems allude to their subject (the umbrella poem never said "umbrella"). Read
   `subject_rate` as a lower bound until the team decides how to handle it.
2. Bootstrap is slower now that `compute_all` also runs phrases and cross-subject
   similarity; Task 4 should profile before the full run.
3. Not yet checked on real output: open 10 poems containing the top word and top phrase
   from the first real run and confirm the counts.

## Conventions

- Every random step takes `seed` (default `collapse.DEFAULT_SEED = 42`).
- Every script takes `--config` and `--out`.
- **Never commit** `data/generations/` or `prompts_heldout.jsonl` (already in
  `.gitignore`), per the original study's release policy. API keys go in environment
  variables named by `api_key_env` in the configs, never in files.
- One branch per task (`task1-prompts`, `task2-generation`, `task3-metrics`,
  `task4-report`). Merge to `main` only with `pytest` passing.
- 10-minute stand-up at each checkpoint (M0–M4 in the handoff doc).
