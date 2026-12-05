# Poetry Collapse Benchmark

Measures how homogeneous ("collapsed") a model's poems are, using transparent lexical
counts. Method after Jacob Matthews's poetry-generation study (presented Nov 10, 2026,
Cornell FREN 3526). **Scope:** this measures collapse, not creativity.

The result is a profile per model: each measure reported on its own, never combined into
a single score.

The full plan, data contracts and per-task specs are in
[the hackathon handoff doc](Poetry%20Collapse%20Benchmark%20Hackathon%20Handoff.md). Read your task's section there first.

## Where things stand (Dec 5, 2026)

| Stage | Status |
| --- | --- |
| Prompts | **Done.** 1,000 prompts frozen (800 public, 200 held out) |
| Generation runner | **Code done.** Only a 100-poem pilot has been generated, from Claude Haiku, which can't be a model under test (it wrote the prompts) |
| Measures | **Done.** All nine measures, including rhyme, merged to `main` on Dec 5; tested on the 60-poem fixture |
| Baseline, bootstrap | **Done** (PR #5). `baseline` and `ci` sections written on the fixture; waiting on real poems for the M2 and full runs |
| Report | **Not started** |
| Fixture | **Done.** 60 poems from 2 models (see Data contracts) |

`pytest`: 156 passed, 0 skipped.

## Remaining work

Four teammates, one area each. Put your name in the table, work on your branch, and tick
items off here as they merge.

| Teammate | Area | Name | Branch | Must deliver by |
| --- | --- | --- | --- | --- |
| 1 | Measures | ___ | `task3-metrics` | `compute_all` and `rhyme_stats` merged by **M2** |
| 2 | Models and generation | ___ | `task2-generation` | Sample poems by **M2**, full run by **M3** |
| 3 | Baseline, bootstrap, scoring pipeline | ___ | `task4-baseline` | Working `baseline` and `ci` sections by **M2** |
| 4 | Report and release | ___ | `task4-report` | Report skeleton by mid-hackathon, final by **M4** |

Suggested people: Teammate 1 is Task 3's current owner (they already have most of the
code), Teammate 2 is Task 2's owner (they built the runner), Teammate 3 is Task 4's
owner, and Teammate 4 is Task 1's owner, who is now free.

**First, together (10 minutes):** sign off on the new score-file keys (`phrases`,
`cross_subject`, `adherence`, and `rhyme` moving to Task 3), since every task reads or
writes them.

**Who waits on whom:** Teammate 3 needs Teammate 1's `compute_all` and `rhyme_stats`, so
Teammate 1 merges first. Teammate 4 needs score files: from the fixture once Teammates 1
and 3 merge, and real ones after M3. Teammate 2 depends on no one and should start now:
every real number waits on their runs.

### Teammate 1: Measures

- [x] Push the Task 3 code to `task3-metrics`. Before merging, remove the single score:
  `homogeneity.py`, `config/homogeneity.yaml`, the `homogeneity` stage, `--config` and
  `test_homogeneity.py`.
- [x] Implement rhyme: `line_end_words`, `rhyme_pairs` (nearest earlier rhyme within 4
  lines) and `rhyme_stats`. Count each distinct pair once per poem, so villanelle
  refrains don't inflate the numbers.
- [x] **Cross-subject fix:** compare only pairs in different forms, for both the
  cross-subject and same-subject values. (Each subject appears once per form, so
  same-subject pairs are always different forms; mixing in same-form pairs on the
  cross-subject side biases the result toward "subject doesn't matter".)
- [x] **Plurals:** move `word_variants()` from `prompts/validate.py` into `common/text.py`,
  and use it in the subject check, the phrase filter and the cross-subject filter.
- [x] **Repeat counting** (with Teammate 3): repeated openings, phrases and titles count
  only across different `prompt_id`s, so bootstrap copies of a poem don't count as repeats.
- [x] Update the comments that still say Task 4 owns rhyme: `src/collapse/__init__.py`,
  the `rhyme.py` header and the `test_rhyme_baseline.py` header.
- [x] Use the 60-poem fixture to test `self_similarity`, the same-subject value and
  `vocab`. Get `test_compute_all_on_fixture` passing.
- [ ] On the first real run, open 10 poems containing the top word and the top phrase,
  and confirm the counts.

### Teammate 2: Models and generation

The biggest job, mostly waiting on compute, so start right away.

- [ ] **Pick the models:** 3 to 5 open-weight models from different families, including
  two sizes of one family. No Claude models: Claude Haiku wrote the prompts.
- [ ] Put the exact names, versions, providers and default sampling settings in
  `config/models.yaml`, replacing the two placeholders.
- [ ] Serve the models with vLLM or Ollama, and test the adapter against each one.
- [ ] **M2:** run every model on the 20 sample prompts, hand-check 30 parsed outputs, and
  fix parsing problems.
- [ ] **M3:** run all 1,000 prompts per model. Re-run empty or truncated rows once, and
  reach at least 97% `ok`. Log tokens, time, failures, and how many poems came back
  without a title.
- [ ] Keep `data/generations/` out of git (already gitignored).

### Teammate 3: Baseline, bootstrap and scoring pipeline

- [x] Implement `shuffled_corpus` (`baseline/shuffle.py`).
- [x] Implement `bootstrap_ci` with the duplicate fix. Bootstrap resamples contain copies
  of the same poem, and a copy must not count as a repeat: on 1,000 poems with no repeated
  opening, the naive count gives about 0.63 instead of 0. Add that as a test.
  (The measures already count repeated openings, phrases and titles only across different
  `prompt_id`s, so `bootstrap_ci` can resample plainly; the test checks that it holds.
  Self-similarity now also skips pairs with the same `prompt_id`, since a copy paired
  with itself scores 1.)
- [x] **Speed:** compute every number in one pass per resample, instead of rerunning
  `compute_all` 1,000 times per number (`bootstrap_cis`). Profiled on a made-up
  1,000-poem corpus: about 0.3–0.5 s per resample, so roughly 25–40 min for 5 models at
  B=1000. Use `--B 200` if that's too slow.
- [x] **Coverage:** extend `headline_scalars()` with the new numbers (`repeated_share`,
  phrase share, cross-subject and same-subject Jaccard). Use `.get()` so
  `test_headline_scalars` still passes.
- [x] Run `score.py` end to end on the fixture.
- [ ] Run it on the M2 sample. Check the stage times it prints, and check that
  `distinct_per_titled`'s interval is centered on its value (it read about 0.03 high on
  made-up poems that reused the same titles).
- [ ] Run it on the full M3 run.

### Teammate 4: Report and release

- [ ] Implement `report/report.py`: `load_scores`, `profile_table`, `top10_lists` (add
  phrases), `make_figures` (the four figures) and `build_report`.
- [ ] Add rows to the Step 5 profile table in the handoff doc: top phrase and share,
  cross-subject vs. same-subject Jaccard, and adherence rates with the flag.
- [ ] By mid-hackathon, build the report skeleton from the fixture's score files.
- [ ] **M4:** fill in the real numbers. Write the method summary crediting Matthews, the
  scope note (collapse, not creativity), and the findings and limitations.
- [ ] Send Matthews the nine questions in the handoff doc's Gaps table before presenting
  this as a replication.
- [ ] **Before the repo goes public:** move the 20 held-out subjects out of
  `config/subjects.yaml` into the gitignored `config/subjects_heldout.yaml`.
- [ ] **Before the repo goes public:** purge `data/prompts/prompts_heldout.jsonl` and
  `data/prompts/progress.jsonl` from the git history (e.g. `git filter-repo`).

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

| Teammate | Your code | Your config | Your tests |
| --- | --- | --- | --- |
| 1 Measures 1–9, including rhyme | `src/collapse/metrics/`, `src/collapse/rhyme/` | — | `tests/test_metrics.py`, the rhyme tests in `test_rhyme_baseline.py` |
| 2 Models and generation | `src/collapse/generate/` | `config/models.yaml` | `tests/test_parse.py` |
| 3 Baseline, bootstrap, scoring | `src/collapse/baseline/`, `report/bootstrap.py`, `scripts/score.py` | — | the baseline and bootstrap tests in `test_rhyme_baseline.py` |
| 4 Report and release | `src/collapse/report/report.py`, `scripts/build_report.py` | `config/subjects.yaml` (held-out move) | — |
| Prompt pipeline (done, frozen) | `src/collapse/prompts/` | `config/forms.yaml`, `subjects.yaml`, `generators.yaml` | `tests/test_grid.py`, `test_validate.py`, `test_pipeline.py` |
| Shared | `src/collapse/common/` (everyone) | — | `tests/test_common.py` |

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
  the `baseline` and `ci` sections: `word_share_top1`, `opening_top1_share`,
  `opening_repeated_share`, `distinct_per_titled`, `self_sim_<form>`, `phrase_top1_share`,
  `cross_subject_jaccard`, `same_subject_jaccard`, `rhyme_top10pct_share`.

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
Each stage prints its run time; `--B` sets the number of bootstrap resamples (default 1000).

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
| `openings` | `metrics/openings.py` | First 3 words of each poem; top 10, `top1_share`, and `repeated_share` (share of poems whose opening also opens a poem from a different prompt) |
| `titles` | `metrics/titles.py` | Normalized titles: `n_titled`, `distinct_per_titled`, top 10 (each `prompt_id` counted once) |
| `self_similarity` | `metrics/similarity.py` | Mean pairwise Jaccard of content words within each form (2,000 sampled pairs above that) |
| `vocab` | `metrics/vocab.py` | Top-50 word overlap between models; words over-represented in one model |
| `phrases` | `metrics/phrases.py` | 4-word sequences recurring across poems from at least 2 different prompts, counted once per poem |
| `cross_subject` | `metrics/cross_subject.py` | Mean Jaccard between poems on *different* subjects (`mean_jaccard`), each poem's subject words removed; same-subject value for contrast; different-form pairs only |
| `rhyme` | `rhyme/rhyme.py` | Distinct rhyme pairs (capability), share taken by the top 10% of pairs (`top10pct_share`, use), top 10 pairs, dictionary miss rate; each pair counted once per poem |
| `adherence` | `metrics/adherence.py` | Did the poem fit its form, and does it name its subject? Reported as a flag |

**Choices worth knowing**

- **Rhyme counting:** each line pairs with at most one earlier line: the nearest one,
  within 4 lines, that rhymes with it. AABB and ABAB give 2 rhymes; a limerick gives 3.
  Repeating a word is not a rhyme. The CMU Pronouncing Dictionary decides what rhymes.
  Each distinct pair counts once per poem, so a villanelle's refrain doesn't inflate it.
- **Phrases:** n-grams made only of stopwords are dropped, and so are n-grams whose
  content words all come from the poem's own subject (plurals folded), so "frog"
  repeating across poems about "frogs" doesn't count as collapse.
- **Cross-subject similarity** tests the study's central claim, that poems converge
  whatever the prompt asks. If the cross-subject value is close to the same-subject
  value, the subject barely changes what the model writes. Only pairs in different forms
  count, on both sides, so two haiku don't look alike just for being haiku. Up to 5,000
  sampled pairs.
- **Plurals** are folded the same way everywhere (`common.text.word_variants`): the
  prompt check, the subject check, the phrase filter and the cross-subject filter.
- **Copies are not repeats:** repeated openings, phrases and titles count only across
  different `prompt_id`s, and self-similarity pairs only poems with different
  `prompt_id`s, so bootstrap resamples don't invent repeats or similarity.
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

1. The subject check is too strict: even with plurals folded, it passes 76% of
   fixture-model-a's poems and 38% of fixture-model-b's, so both get flagged. Good poems
   allude to their subject instead of naming it. Read `subject_rate` as a lower bound
   until the team decides how to handle it (lower threshold, informational only, or a
   non-lexical check).
2. Not yet checked on real output: open 10 poems containing the top word and top phrase
   from the first real run and confirm the counts.

## Conventions

- Every random step takes `seed` (default `collapse.DEFAULT_SEED = 42`).
- Every script takes `--config` and `--out`.
- **Never commit** `data/generations/` (already in `.gitignore`), per the original
  study's release policy. `data/prompts/prompts_heldout.jsonl` and
  `data/prompts/progress.jsonl` are committed so the team shares one prompt set; they
  hold the held-out prompts, so remove them from the git history before the repo goes
  public. API keys go in environment
  variables named by `api_key_env` in the configs, never in files.
- One branch per teammate (`task3-metrics`, `task2-generation`, `task4-baseline`,
  `task4-report`; see Remaining work). Merge to `main` only with `pytest` passing.
- 10-minute stand-up at each checkpoint (M0–M4 in the handoff doc).
