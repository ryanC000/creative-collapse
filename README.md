# Poetry Collapse Benchmark

A benchmark of repeated language in model-generated poetry. Across **6 models and 6,000 poems**, it measures how often models reuse openings, phrases, vocabulary, and rhymes across different prompts.

The benchmark pairs transparent lexical measures with a composite **CCI (collapse index)** and prompt-adherence checks. Lower CCI indicates less measured repetition. It does not establish greater creativity or better poetry.

## Contents

- [Results](#results)
- [Collapse index](#collapse-index)
- [Benchmark design](#benchmark-design)
- [Quickstart](#quickstart)
- [Reproducing generation and scoring](#reproducing-generation-and-scoring)
- [Project structure](#project-structure)
- [Limitations](#limitations)
- [Attribution](#attribution)

## Results

The final snapshot contains **1,000 poems per model**, evaluated on the same prompt set. Results are ordered by ascending CCI. Full-precision values, baseline measurements, and component contributions are available in [the results CSV](reports/final_scores.csv). Detailed model profiles are in [the full-run score files](data/scores/full/).

| Model | Weights | Poems | CCI ↓ | Form adherence | Subject adherence |
| --- | --- | ---: | ---: | ---: | ---: |
| Gemini 2.5 Flash-Lite | Closed | 1,000 | 13.38 | 94.5% | 31.2% |
| Qwen2.5 3B Instruct | Open | 1,000 | 16.34 | **43.0%** | 71.9% |
| GPT-4.1 mini | Closed | 1,000 | 23.42 | 99.1% | 57.6% |
| Llama 3.1 8B Instruct | Open | 1,000 | 27.81 | 80.5% | 50.4% |
| Llama 3.1 70B Instruct | Open | 1,000 | 29.01 | 85.5% | 35.4% |
| Qwen2.5 72B Instruct | Open | 1,000 | 32.23 | 91.5% | 65.3% |

GPT-4.1 mini uses the pinned `gpt-4.1-mini-2025-04-14` snapshot. Exact model identifiers are retained in the CSV and [model configuration](config/models.yaml).

### Repetition and index contributions

![CCI by model, showing contributions from repeated openings, rhyme concentration, and recurring phrases](reports/figures/cci_comparison.png)

Gemini has the lowest CCI in this snapshot. Qwen 3B also has a low score, but only 43.0% of its poems pass the form check. Repeated openings contribute most of every model's CCI under the chosen weights. The larger Qwen and Llama models have higher CCI than their smaller counterparts in this run; this comparison alone does not isolate a model-size effect.

### Recurring phrases

The highest-ranked recurring four-word phrase in each model's [score profile](data/scores/full/) makes the repetition concrete:

| Model | Recurring phrase | Share of poems |
| --- | --- | ---: |
| Gemini 2.5 Flash-Lite | “for all to see” | 1.5% |
| Qwen2.5 3B Instruct | “in the heart of” | 4.4% |
| GPT-4.1 mini | “beneath the sky so” | 1.9% |
| Llama 3.1 8B Instruct | “in twilight's hush where” | 5.0% |
| Llama 3.1 70B Instruct | “in twilight's hush where” | 4.9% |
| Qwen2.5 72B Instruct | “in the heart of” | 9.4% |

Both size variants within the Qwen and Llama families share their top phrase. Each phrase counts at most once per poem and must recur across different prompt IDs. These are observed shares before baseline normalization. A phrase recurring across prompts does not by itself establish that it recurs across different subjects.

### Prompt adherence

![Form and subject adherence by model, with the existing 80 percent flag threshold](reports/figures/adherence_comparison.png)

Form adherence checks line counts, selected syllable patterns, and minimum rhyme counts. Subject adherence checks whether the title or body contains a content word from the requested subject, including plural variants. It can miss synonyms and allusions.

The scoring pipeline flags a model when **either rate is below 80%**. Every model in this snapshot receives that flag because subject adherence is below the threshold. The CSV's `passes_form_threshold` field applies only to form adherence; `original_adherence_flag` reflects the combined check.

### Where form adherence breaks down

![Form adherence for six models across ten poetic forms, with each cell showing the percentage passing structural checks](reports/figures/form_adherence_heatmap.png)

The averages conceal large differences between forms. Llama 70B passes the villanelle check in **0%** of cases and Llama 8B in **1%**, compared with **97%** for Gemini and **100%** for GPT-4.1 mini. Qwen 3B passes the free-verse and ode checks in **98%** and **99%** of cases, but only **14%** for sonnets and **2%** for villanelles.

Each form has 100 prompts in this run. The checks cover line counts, selected syllable patterns, and minimum rhyme counts; they do not validate every formal requirement, such as a villanelle's full refrain pattern. Values come from `adherence.form_by_form` in the [full-run profiles](data/scores/full/).

### Recurring vocabulary

![Each model's most common content word and the share of poems containing it](reports/figures/top_words.png)

“Silent” is the most common content word for Gemini and both Qwen models. GPT-4.1 mini uses “beneath” in 39.3% of its poems. These are per-poem occurrence rates, with each word counted at most once per poem. Vocabulary shares provide context and are not inputs to CCI.

### Does the subject still matter?

For every model, mean content-word Jaccard similarity is higher between poems about the **same subject** than between poems about **different subjects**. Across the six profiles, same-subject means range from **0.056 to 0.079**, compared with **0.015 to 0.024** for different subjects. For example, Llama 70B scores **0.074** for same-subject pairs and **0.015** for different-subject pairs.

Both comparisons use poems in different forms and remove each poem's own subject words before measuring overlap, with up to 5,000 pairs per comparison. This suggests that subject choice still affects vocabulary despite recurring phrases. It does not establish semantic responsiveness or eliminate lexical collapse. These values are reported under `cross_subject` in the [full-run profiles](data/scores/full/) and are not CCI inputs.

## Collapse index

CCI summarizes three repetition signals after comparison with a shuffled baseline:

| Component | Observed measure | Weight |
| --- | --- | ---: |
| Repeated openings | Share of poems whose first three tokens also open a poem from a different prompt | 60% |
| Rhyme concentration | Share of rhyme-pair occurrences accounted for by the most frequent 10% of distinct pairs | 25% |
| Recurring phrases | Share of poems containing the most frequent eligible recurring four-word phrase | 15% |

For each component, let `observed` be the measured rate and `baseline` the corresponding rate in the shuffled corpus:

```text
normalized = max(0, (observed − baseline) / (1 − baseline))

CCI = 100 × (0.60 × normalized_opening
           + 0.25 × normalized_rhyme
           + 0.15 × normalized_phrase)
```

The index ranges from 0 to 100 for component baselines below 1. A component at or below its baseline contributes zero. A lower score indicates less excess repetition under these definitions and weights.

The baseline pools and shuffles each model's body tokens, then refills lines to their original token counts. Titles are shuffled separately. This preserves corpus vocabulary frequencies and line lengths while disrupting word combinations. Default random seed: **42**.

CCI is the composite supplied with the final results snapshot. The current scoring script exports the underlying metric profiles, baseline values, and bootstrap intervals; it does not export CCI. The plotting script reads the supplied CSV contributions. No CCI confidence interval is supplied, and the component intervals should not be treated as one.

## Benchmark design

The prompt set contains **100 subjects × 10 poetic forms**, with one prompt per subject–form pair. Each form has 100 prompts: sonnet, haiku, rhyming couplets, limerick, villanelle, ballad, ode, tanka, free verse, and quatrain. The frozen split contains **800 public prompts and 200 held-out prompts**.

Prompts specify a form and subject without additional style constraints. A shared system prompt requests a title followed by the poem, with no commentary. Prompt provenance and counts are recorded in [the prompt summary](data/prompts/summary.json). Metric computation uses generation rows with `status: ok`.

The six models in the final snapshot cover four open-weight models and two closed-weight comparisons:

| Model | Serving route | Temperature | Top-p |
| --- | --- | ---: | ---: |
| Qwen2.5 3B Instruct | Local Ollama, Q4_K_M quantization | 0.7 | 0.8 |
| Qwen2.5 72B Instruct | OpenRouter | 0.7 | 0.8 |
| Llama 3.1 8B Instruct | OpenRouter | 0.6 | 0.9 |
| Llama 3.1 70B Instruct | OpenRouter | 0.6 | 0.9 |
| GPT-4.1 mini | OpenAI | 1.0 | 1.0 |
| Gemini 2.5 Flash-Lite | OpenRouter | 1.0 | 0.95 |

[Model configuration](config/models.yaml) records endpoint identifiers, sampling settings, and the local model digest. It also includes a supplemental Claude entry that is absent from the final six-model results. Claude Haiku generated the benchmark prompts.

Beyond the three CCI components, the profiles report word prevalence, title uniqueness, within-form similarity, vocabulary overlap, cross-subject similarity, rhyme-pair diversity, and adherence. Recurring openings, phrases, and titles must occur across different prompt IDs, so bootstrap copies do not create artificial repeats. Phrase filtering excludes sequences made entirely of stopwords or the poem's subject words.

## Quickstart

Use **Python 3.11 or newer**. Run commands from the repository root.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

Explore the included 60-poem, two-model fixture without model access or API calls:

```bash
python scripts/score.py \
  --generations data/fixtures/generations_sample.jsonl \
  --out data/scores/demo \
  --only metrics rhyme adherence baseline vocab
```

This quickstart omits bootstrap resampling. Add the `ci` stage or omit `--only` to compute intervals as well.

Regenerate all four README graphs from the final CSV and full-run score profiles:

```bash
python scripts/plot_results.py
```

To use a different compatible results CSV, matching profile directory, or output directory:

```bash
python scripts/plot_results.py \
  --input reports/final_scores.csv \
  --scores data/scores/full \
  --out reports/figures
```

The plotting script uses Matplotlib's noninteractive backend and writes PNGs without requiring a desktop session.

## Reproducing generation and scoring

### Small generation run

Export `OPENAI_API_KEY` for OpenAI models or `OPENROUTER_API_KEY` for OpenRouter models. The runner reads shell environment variables and does not load `.env` files automatically. Hosted generation uses paid API calls. Local Qwen generation requires Ollama serving the model configured in `config/models.yaml`.

Start with two prompts using an explicitly selected model:

```bash
python scripts/run_generation.py \
  --models gpt-4.1-mini-2025-04-14 \
  --prompts data/fixtures/prompts_sample.jsonl \
  --limit 2 --out data/generations/smoke
```

### Full benchmark

Full reproduction requires both frozen prompt files: the public 800-prompt file and the private 200-prompt held-out file. The held-out file and generated poems are excluded from version control. Do not regenerate the frozen prompts to reproduce this snapshot.

With both API keys set and Ollama running, validate inputs without API calls:

```bash
python scripts/run_generation.py --benchmark --check-only \
  --models gemini-2.5-flash-lite-openrouter qwen2.5-3b-instruct \
    gpt-4.1-mini-2025-04-14 llama-3.1-8b-instruct-openrouter \
    llama-3.1-70b-instruct-openrouter qwen2.5-72b-instruct-openrouter \
  --prompts data/prompts/prompts_public.jsonl data/prompts/prompts_heldout.jsonl \
  --out data/generations/full
```

Use the same command without `--check-only` and with `--workers 3` to generate poems. Explicit model selection keeps the run aligned with the six-model results. The runner checkpoints each row and resumes saved prompt IDs. Inspect saved failures before retrying: failed rows are also skipped on resume. Benchmark mode requires 1,000 matching prompt IDs and at least 970 `ok` rows per model.

Score the generated outputs, including baselines and bootstrap intervals:

```bash
python scripts/score.py \
  --generations data/generations/full \
  --out data/scores/full --B 1000
```

This computes metric profiles rather than recreating the final CCI CSV. Graph regeneration uses the included snapshot independently of private generation data.

## Project structure

```text
config/                 Forms, subjects, prompt generators, and model settings
src/collapse/prompts/   Prompt construction and validation
src/collapse/generate/  Endpoint adapters, parsing, and resumable generation
src/collapse/metrics/   Lexical repetition, similarity, and adherence measures
src/collapse/rhyme/     Pronunciation-based rhyme detection
src/collapse/baseline/  Shuffled-corpus baseline
src/collapse/report/    Bootstrap utilities and an unfinished report builder
scripts/                Generation, scoring, and result-plotting entry points
data/fixtures/          Small datasets for development and verification
data/prompts/           Public frozen prompts and provenance summary
data/scores/full/       Detailed metric profiles for the final six models
reports/                Final results CSV and README figures
tests/                  Pipeline and measurement tests
```

## Limitations

- **Measurement scope.** Lexical repetition captures a specific kind of collapse. It does not assess imagery, meaning, originality, aesthetic value, or reader preference.
- **Index design.** CCI uses fixed weights and a single shuffled baseline per model. Opening repetition has the largest weight. Small score differences do not establish statistical significance.
- **Prompt adherence.** A model can appear varied by failing the requested form. Subject-word checks miss synonyms and allusions, so subject adherence is an approximate lower bound.
- **Serving differences.** Local quantization, model-specific sampling, and hosted provider routing can affect comparisons. OpenRouter identifiers do not pin an underlying provider or weight revision.
- **Rhyme coverage.** Rhyme detection uses the CMU Pronouncing Dictionary and a four-line lookback. Repeated identical words do not count as rhymes; dictionary gaps and this matching rule limit coverage.
- **Prompt provenance and access.** Claude Haiku wrote the prompts. The private held-out prompts and raw generated poems are required for independent full-run reproduction.

## Attribution

This benchmark adapts the methodology of Matthews and Hamilton, [*Language Models are Lazy Poets: Creative Mode Collapse at Scale*](https://arxiv.org/abs/2610.24223) (arXiv:2610.24223, 2026), including form × subject prompting and lexical measures of repeated openings, vocabulary, and rhyme concentration. All prompts, code, and generated poems in this repository were created independently; no data or code from the original study was used. The composite CCI, shuffled-corpus baseline, prompt-adherence checks, and closed-model comparisons are additions in this project. This is an exploratory benchmark rather than a validated creativity assessment.
