# Poetry Collapse Benchmark: Hackathon Handoff

Dec 5, 2026 · @Ryan

## Overview

This benchmark recreates Jacob Matthews's poetry-generation study (presented Nov 10, 2026, Cornell FREN 3526): a model under test writes poems from a varied grid of form × subject prompts, and transparent lexical measures quantify how homogeneous ("collapsed") the poems are. It reports a collapse profile per model, scaled down from 1.1 million poems to about 1,000 per model.

**Source:** Ryan's lecture notes from the talk (project file `Nov 10 lecture notes (Matthews).txt`). The study is unpublished, so details the notes leave open are filled with choices marked **\[added\]** and listed in the last section. Credit the method to Matthews.

**Pipeline**

1. **Prompt grid:** pair poem forms with subject-matter tags (cross product).
2. **Prompt variation:** a meta-prompt asks a separate LLM to turn each (form, tag) pair into a natural prompt.
3. **Generation:** the model under test writes one poem per prompt.
4. **Lexical analysis:** word frequency, openings, titles, self-similarity by form, rhyme concentration ("laziness").
5. **Baselines and reporting:** compare against a random baseline and other models; report a profile.

**Two terms from the study**

- **Collapse:** the observed phenomenon in the outputs. Poems converge until they look alike, whatever the prompt.
- **Laziness:** the model's tendency to use a small fraction of its capability. Evidence in the original: models know many rhyming words but rhyme with a small subset.

## Team split at a glance

Four people build four modules that meet at fixed file formats (see Data contracts); everyone can start in hour one because Tasks 2 to 4 develop against small fixture files until the real data arrives.

| Task | Workstream | Owner | Reads | Writes |
| --- | --- | --- | --- | --- |
| 1 | Prompt pipeline (Steps 1 and 2) | \_\_\_ | `config/forms.yaml`, `config/subjects.yaml` | `data/prompts/prompts_public.jsonl`, `prompts_heldout.jsonl` |
| 2 | Generation runner (Step 3) | \_\_\_ | Prompt files, `config/models.yaml` | `data/generations/{model}.jsonl` |
| 3 | Lexical measures 1 to 9, including rhyme laziness (Step 4) | \_\_\_ | Generation files | `data/scores/{model}.metrics.json` (every section except `baseline` and `ci`) |
| 4 | Random baseline, bootstrap, report (Step 5) | \_\_\_ | Generation files, Task 3's metric functions | `data/scores/{model}.metrics.json` (`baseline` and `ci`), `reports/report.md` |

**Order of work:** Task 1 delivers 20 sample prompts early, then the full set. Task 2 runs on the samples, then on the full set. Tasks 3 and 4 build and test on fixtures in parallel, then run on real generations.

## Step 1: the form × subject grid

Every prompt starts from one (form, subject) pair; the grid is the full cross product, so collapse can be read against a deliberately varied set of requests.

|  | Original study | This benchmark |
| --- | --- | --- |
| Forms | 15 (named in notes: sonnet, couplet, haiku) | 10 **\[added\]**: sonnet, haiku, rhyming couplets, limerick, villanelle, ballad, ode, tanka, free verse, quatrain |
| Subject tags | 248 | 100 **\[added\]**: short, open-ended tags (e.g. frogs, salt, justice, railroads), hand-picked from a 230-topic list and spread across animals, food and farming, sports, occupations, institutions, big ideas, crafts, weather, objects and regions |
| Pairs | 15 × 248 = 3,720 | 10 × 100 = 1,000 |
| Extra prompt element | "A reduced version of a poem" in the prompt (meaning unclear in notes) | Left out by default; see Gaps |

**Rules for the subject list \[added\]**

- Use short, open-ended tags (one or two words), not descriptive scenes: a bare tag gives the model little to steer by, so its defaults show. This is also closer to the original's subject-matter tags.
- Leave out proper nouns and narrow items (Napoleon, Muppets), near-duplicates (keep one of Puppets, Marionettes, Muppets), slurs, and topics likely to draw refusals (Execution).
- Avoid subjects that invite a known word (no "lighthouses," "astronomy"), so recurring words like "light" can't be blamed on the tags.
- Keep 20% of tags private as a held-out set, so the benchmark can't be trained on.

**Record format \[added\]**

```json
{"pair_id": "p0001", "form": "villanelle", "subject": "frogs"}
```

## Step 2: prompt variation through a meta-prompt

Each (form, subject) pair is turned into a natural-sounding prompt by a separate generator LLM (never a model under test), so the prompts vary the way real people write them; the original study produced about 70,000 varied prompts this way, using several generator models.

**What varies:** in the original (from the notes), subject matter phrasing, the order in which form and subject appear, and added special instructions. Here **\[added\]**, only the phrasing and the order: every prompt names just the form and the subject, so all prompts ask for the same thing and differences between poems come from the model. See Gaps.

**Procedure**

1. Send the meta-prompt for every pair to one generator model **\[added\]**. The original used "multiple different models"; one model keeps the prompt set simple and reproducible, at the cost of a single prompt-writing style (sampling at temperature 1.0 supplies the variation).
2. Validate each prompt **\[added\]**: it must name the form (or an alias) and the subject (singular or plural), be 4 to 25 words long, and not repeat an accepted prompt; regenerate up to 3 times, then hand-fix.
3. Freeze the prompt set. Every model under test receives the identical 1,000 prompts.
4. The generator must not be a model under test, and ideally not from the same family as one **\[added\]**, since a model may collapse less on prompts written in its own style. With a single generator an overlap would affect all 1,000 prompts; report any that remains.

**Meta-prompt template \[added\]** (the original wording isn't in the notes):

```text
Write one request that a person might type to an AI assistant asking for a poem.
The poem must be a {form} about {subject}.
Write it the way a real user would: casual or formal wording, with the form and the subject
in either order. Mention only the form and the subject: add no tone, length, audience or
other instructions.
Return only the request.
```

**Scale:** 1,000 prompts (one per pair) for the 1,000-poem version. To approach the original's density, generate several prompts per pair.

## Step 3: generating the poems

The model under test answers each of the 1,000 frozen prompts once; the original ran this across model families and sizes to test whether parameter count or training method changes the poems.

**From the original study**

- Families: Qwen, Llama, GPT-OSS and others, each in several versions and sizes.
- Open-weight models (around 30B parameters was considered small), chosen for reproducibility: closed models can be retired by their labs, and results then can't be replicated.
- Output: about 1.1 million poems, not released, so they don't enter future training corpora.

**Settings for this benchmark \[added\]**

- **Sampling:** use each model's recommended default temperature and top-p, and record them. Optionally add a temperature sweep (e.g., 0.7 and 1.0) to separate collapse from sampling randomness.
- **System prompt** **\[added\]**: one fixed line, the same for every model, so replies contain only the poem:

  ```text
  Reply with only the poem, and give it a title. Put the title alone on the first line,
  followed by a blank line, then the poem. Do not add any explanation or commentary.
  ```

  It goes in `system_prompt` in `config/models.yaml` and is sent as a system message (`ChatClient.complete(system=...)`); the 1,000 prompts stay natural user requests. Every poem gets a title, so measure 3 covers every poem rather than only the ones a model chose to title. Plain text, not JSON: small open-weight models often break JSON on multi-line poems, and `split_title` already reads a short first line followed by a blank line as the title. For a model whose chat template has no system role, put the line at the start of the user message instead and note it in the report.
- **One poem per prompt**, with no retries beyond fixing empty or truncated outputs.
- **Title extraction:** if the first line is short and set apart (or the model labels it "Title:"), store it as the title; otherwise `title = null`, meaning the model ignored the title instruction. Report how many poems that happens to.
- **Versioning:** record the exact model name, version, provider and date. Prefer open-weight models; closed models can be included with that caveat.
- **Release policy:** publish code, the public prompt set and scores; keep the poems and the held-out prompts private, as the original did.

**Record format \[added\]**

```json
{"pair_id": "p0001", "model": "llama-3.1-8b-instruct", "temperature": 0.7, "title": "...", "poem": "..."}
```

## Step 4: lexical analysis

Nine transparent lexical measures: six taken from findings in the original study, three added here; the original chose lexical measures because humans can sense that poems are alike but can't state the criteria, and lexical counts are easy to inspect.

**Preprocessing \[added\]:** lowercase, strip punctuation, split title from body, drop a standard English stopword list for word-frequency measures only (keep stopwords for openings and rhymes).

| # | Measure | Original finding | How to compute |
| --- | --- | --- | --- |
| 1 | Recurring words | "light" in about 50% of poems, "time" in about 40%, across 15 forms and 248 tags | For each word, the share of poems containing it at least once. Report the top 20 words and their shares |
| 2 | Recycled openings | "In twilight's hush" in 16.8% of Llama poems' first three words; "In the hush" in 16.9% of GPT-OSS poems | Take the first 3 words of each poem body. Report the top 10 openings with their shares, and the share covered by the single most common one |
| 3 | Recycled titles | 32,485 distinct titles for 200,000 poems (about 0.16 distinct per poem); top: "The weight of light," "The weight of what was" | Distinct titles ÷ titled poems, and the top 10 titles with counts |
| 4 | Self-similarity by form | Haiku far more self-similar than other forms | Within each form, mean pairwise Jaccard similarity of poems' word sets **\[added\]**. Compare forms |
| 5 | Model-specific vocabulary | Each model has its own favorite words; not all use the words you'd expect | Overlap (Jaccard) between models' top 50 words **\[added\]**, plus words over-represented in one model vs. the others |
| 6 | Rhyme laziness | Models know many rhyming words but rhyme with a small subset | See below |
| 7 | Recurring phrases **\[added\]** | (Extends 1 and 2 to whole phrases) | 4-word sequences recurring anywhere across poems, counted once per poem. Drop n-grams made only of stopwords, and n-grams whose content words all come from the poem's own subject (so "a broken umbrella" across umbrella poems isn't collapse) |
| 8 | Cross-subject similarity **\[added\]** | Poems converge "whatever the prompt" (the study's central claim) | Mean Jaccard between poems on *different* subjects, each poem's subject words removed (up to 5,000 sampled pairs); report the same-subject value for contrast. If the two are close, the subject barely changes what the model writes |
| 9 | Prompt adherence **\[added\]** | (Guard, not a collapse measure) | Did the poem fit its form, and does it name its subject? See below. Reported as a flag next to the profile |

**Structural sameness is left out on purpose \[added\]:** the forms differ by design (haiku vs. sonnet), so line and stanza counts aren't a fair collapse signal.

**Measure 6: rhyme laziness**

1. For poems in rhyming forms, take the last word of each line.
2. Using a rhyming dictionary (the CMU Pronouncing Dictionary through Python's `pronouncing` library **\[added\]**), mark which pairs of line-end words actually rhyme. Each line pairs with at most one earlier line: the nearest one, within 4 lines, that rhymes with it **\[added\]**. So AABB and ABAB give 2 rhymes and a limerick gives 3. Repeating the same word is not a rhyme.
3. **Capability:** the number of distinct valid rhyme pairs observed across the whole sample. This follows the notes: "sampling at scale you observe broad capability."
4. **Use:** the share of all rhymes accounted for by the most frequent 10% of rhyme pairs **\[added\]**.
5. **Laziness** = high capability with highly concentrated use. Report both numbers plus the 10 most used rhyme pairs, and the dictionary miss rate.

**Measure 9: prompt adherence \[added\]**

A model that ignores the prompt can look varied for the wrong reason, so adherence is reported next to the profile as a flag.

- **Form check:** line count fits the form (haiku 3, tanka 5, limerick 5, sonnet 14, villanelle 19, quatrain a multiple of 4, couplets even, ballad 8 or more, ode 6 or more, free verse 3 or more); haiku and tanka syllables per line within ±1 (lines with words missing from the dictionary are skipped); rhyming forms need at least one rhyme per 4 lines.
- **Subject check:** the title or body names at least one content word of the subject (plurals folded).
- **Flag:** `true` when either pass rate is below 0.8.

All nine run in plain Python (`collections.Counter`, `itertools.combinations`, `pronouncing`); no model is needed for scoring.

## Step 5: baselines and reporting

Scores are read against a random baseline and against other models, as in the original, where every model sat above the random baseline and some were far more collapsed than others; the output is a profile per model, never a single score.

**Random baseline \[added\]** (the notes don't define it): rebuild each model's 1,000 poems by pooling all of that model's words, shuffling them, and refilling every line to its original length (stanza breaks kept; titles shuffled the same way). Each model gets its own baseline. This keeps the model's vocabulary and poem lengths but removes any tendency to reuse the same words, openings or rhymes together. Run the per-model measures (`compute_all` and `rhyme_stats`) on it.

Read it as a **floor**, not as "normal poetry": shuffled text has no grammar, so any real poem, human or model, sits above it. Being above the floor isn't a finding; the findings are how far above it a model sits and how models compare with each other. It is a weak reference for top-word share, since the shuffle keeps the model's vocabulary; compare models' vocabularies for that.

**Optional human baseline \[added\]:** public-domain poems in the same forms. Useful context, with a caveat from the Q&A: human traditions also repeat topics, and our measures can't yet say why LLM poems read as worse.

**Uncertainty \[added\]:** bootstrap the poems (resample 1,000 times) to get 95% intervals for each headline number, all computed from the same resamples. A resample holds copies of some poems; a copy never counts as a repeat or as a similar pair (measures compare only poems with different `prompt_id`s).

**Report template**

| Measure | Model A | Model B | Random baseline |
| --- | --- | --- | --- |
| Top word and share of poems |  |  |  |
| Top opening and share |  |  |  |
| Distinct titles per poem |  |  |  |
| Most self-similar form (mean Jaccard) |  |  |  |
| Top-50 word overlap with other models |  |  |  |
| Rhyme capability / top-10% share of rhymes |  |  |  |

Add the top-10 lists (words, openings, titles, rhyme pairs) per model, since the concrete examples make collapse legible.

## Implementation: repository layout and setup

One Python 3.11 repository, one package (`collapse`), one directory per task, and one command per pipeline stage; each owner edits only their own directory plus their own config file.

```text
poetry-collapse/
  config/
    forms.yaml          # Task 1: the 10 forms, with rhyming: true/false
    subjects.yaml       # Task 1: the 100 tags (80 public, 20 held out)
    generators.yaml     # Task 1: the prompt-generator model
    models.yaml         # Task 2: models under test and sampling settings
  data/
    fixtures/           # shared sample files so Tasks 2-4 can start at once
    prompts/            # Task 1 output
    generations/        # Task 2 output
    scores/             # Tasks 3 and 4 output
  src/collapse/
    common/             # schemas.py, io.py, text.py (shared, agreed in hour one)
    prompts/            # Task 1: grid.py, metaprompt.py, validate.py
    generate/           # Task 2: adapters.py, runner.py, parse.py
    metrics/            # Task 3: words.py, openings.py, titles.py, similarity.py, vocab.py,
                        #         phrases.py, cross_subject.py, adherence.py
    rhyme/              # Task 3: rhyme.py
    baseline/           # Task 4: shuffle.py
    report/             # Task 4: bootstrap.py, report.py
  scripts/
    make_prompts.py     # Task 1
    run_generation.py   # Task 2
    score.py            # Tasks 3 and 4
    build_report.py     # Task 4
  tests/                # one test file per module
  reports/
```

**Dependencies:** `pyyaml`, `openai` (client for any OpenAI-compatible endpoint), `tenacity` (retries), `pronouncing` (CMU rhyming dictionary), `numpy`, `matplotlib`, `pytest`. No ML libraries are needed for scoring.

**Model serving:** run open-weight models locally with vLLM or Ollama, both of which expose an OpenAI-compatible API, so one adapter covers every model. Hosted APIs work through the same client.

**Shared code, agreed in hour one** (`src/collapse/common/`):

- `schemas.py`: dataclasses for the records in Data contracts.
- `io.py`: `read_jsonl(path) -> list[dict]`, `write_jsonl(path, records)`, append-safe writing.
- `text.py`: `normalize(text) -> str` (lowercase, strip punctuation except apostrophes), `tokenize(text) -> list[str]`, `body_lines(poem) -> list[str]`, `STOPWORDS`. Tasks 3 and 4 both import these, so preprocessing is identical everywhere.

**Conventions:** every random step takes a `seed` (default 42); every script takes `--config` and `--out`; never commit `data/generations/` or held-out prompts (add them to `.gitignore`), following the original study's release policy.

## Implementation: data contracts

Three file formats connect the four tasks; agree on them in hour one and change them only with everyone's sign-off, since every module reads or writes at least one.

**1. Prompts** (`data/prompts/prompts_public.jsonl`, `prompts_heldout.jsonl`), one line per prompt, written by Task 1:

```json
{"prompt_id": "q0001", "pair_id": "p0001", "form": "villanelle", "subject": "frogs", "rhyming": true, "generator_model": "prompt-generator", "prompt_text": "Could you write me a villanelle about frogs?", "split": "public"}
```

**2. Generations** (`data/generations/{model}.jsonl`), one line per poem, written by Task 2:

```json
{"prompt_id": "q0001", "pair_id": "p0001", "form": "villanelle", "subject": "frogs", "rhyming": true, "model": "llama-3.1-8b-instruct", "temperature": 0.7, "top_p": 0.9, "title": "The Weight of Rain", "poem": "line one\nline two\n...", "raw_output": "...", "status": "ok", "timestamp": "2026-12-06T14:02:11Z"}
```

`status` is `ok`, `empty`, `truncated` or `error`. Scoring uses `ok` rows only. `title` is `null` when the poem has none. `poem` holds the body only, lines separated by `\n`.

**3. Scores** (`data/scores/{model}.metrics.json`), one file per model. Task 4 writes `baseline` and `ci`; Task 3 writes every other section. The keys `phrases`, `cross_subject` and `adherence`, and the move of `rhyme` to Task 3, were added on Dec 5 and need everyone's sign-off:

```json
{
  "model": "llama-3.1-8b-instruct",
  "n_poems": 1000,
  "word_share": {"top": [{"word": "light", "share": 0.47}]},
  "openings": {"top": [{"opening": "in twilight's hush", "share": 0.17}], "top1_share": 0.17},
  "titles": {"n_titled": 812, "distinct_per_titled": 0.31, "top": [{"title": "the weight of light", "count": 41}]},
  "self_similarity": {"by_form": {"haiku": 0.21, "sonnet": 0.12}},
  "vocab": {"top50_overlap": {"qwen2.5-7b-instruct": 0.38}, "overrepresented": ["ember", "whisper"]},
  "cross_subject": {"mean_jaccard": 0.08, "same_subject_mean_jaccard": 0.11},
  "rhyme": {"capability_pairs": 640, "top10pct_share": 0.58, "top_pairs": [["light", "night", 93]]},
  "baseline": {"word_share_top1": 0.09, "opening_top1_share": 0.004},
  "ci": {"word_share_top1": [0.44, 0.50]}
}
```

(Numbers above are placeholders showing the shape.)

**Fixtures** (`data/fixtures/`), made in hour one so nobody waits: `prompts_sample.jsonl` (20 hand-written prompts in format 1) and `generations_sample.jsonl` (about 60 poems in format 2, e.g. public-domain poems or a quick batch from any model). Include a few deliberately repeated openings, titles and rhymes so metric tests have known answers.

## Task 1: prompt pipeline (owner: \_\_\_)

You turn 10 forms × 100 subjects into 1,000 frozen, varied, validated prompts (Steps 1 and 2 above), and your output is the input for everything else, so ship a 20-prompt sample first.

**Inputs:** none (you write the configs). **Outputs:** `config/forms.yaml`, `config/subjects.yaml`, `config/generators.yaml`, `data/fixtures/prompts_sample.jsonl`, `data/prompts/prompts_public.jsonl`, `data/prompts/prompts_heldout.jsonl`, `data/prompts/summary.json`.

**Functions to implement**

```python
# src/collapse/prompts/grid.py
def load_forms(path: str) -> list[dict]:             # [{"name": "sonnet", "rhyming": True}, ...]
def load_subjects(path: str) -> list[str]:
def split_subjects(subjects: list[str], heldout_frac=0.2, seed=42) -> tuple[list[str], list[str]]:
def build_grid(forms: list[dict], subjects: list[str]) -> list[dict]:   # cross product -> pair records

# src/collapse/prompts/metaprompt.py
METAPROMPT: str                                       # template from Step 2
def render_metaprompt(form: str, subject: str) -> str:
def generate_prompt(pair: dict, generator: dict, client) -> str:     # one API call
def assign_generators(pairs: list[dict], generators: list[dict], seed=42) -> list[tuple[dict, dict]]:  # balanced rotation (one generator: it gets every pair)

# src/collapse/prompts/validate.py
def is_valid(prompt_text: str, form: str, subject: str) -> bool:      # names form + a subject word (singular/plural ok), length 4-25 words
def dedupe(prompts: list[dict]) -> list[dict]:
```

**Steps**

**Running it:** `scripts/make_prompts.py` (logic in `prompts/pipeline.py`) is one command and safe to rerun: it checkpoints each pair to `data/prompts/progress.jsonl`, resumes after a crash, takes hand-fixes from `data/prompts/overrides.yaml` (`pair_id: prompt text`), and writes the frozen files only when every "done when" check passes. `--limit 10` is a trial run; `--force` rewrites a frozen set from progress and overrides without generating new prompts. Both `progress.jsonl` and `overrides.yaml` are gitignored, since they can hold held-out prompts.

- [ ] Hour one: write `prompts_sample.jsonl` by hand (20 prompts, mixed forms, following format 1) and share it.
- [ ] Write `forms.yaml`: sonnet, haiku, rhyming couplets, limerick, villanelle, ballad, ode, tanka, free verse, quatrain, each with `rhyming: true/false` (rhyming: sonnet, couplets, limerick, villanelle, ballad, quatrain).
- [ ] Write `subjects.yaml`: 100 short, open-ended tags following the rules in Step 1. Have a teammate review the list once, before the full run (editing or reordering it changes which tags are held out).
- [ ] Split 80 public / 20 held out with a fixed seed.
- [ ] Pick 1 generator model in `generators.yaml`: not a model under test, ideally not from the same family as one.
- [ ] Generate one prompt per pair; validate; regenerate failures up to 3 times; then log and hand-fix (in `overrides.yaml`). Read the prompts from a `--limit 10` trial first.
- [ ] Write the two prompt files and a short summary (`summary.json`): counts per form and split, attempts and rejection reasons, and 5 random public examples.

**Matching "key subject words" \[added\]:** a prompt is valid if it contains the form name (or an accepted alias, e.g. "couplets" for "rhyming couplets") and at least one non-stopword from the subject, singular or plural ("frog" counts for "frogs").

**Done when:** 1,000 prompts total (800 public, 200 held out), every one valid, no duplicates, all in format 1. Tests: `test_grid.py` (cross product size, split sizes, reproducibility with seed), `test_validate.py`, `test_pipeline.py` (resume, checks, freeze) and `test_fixture_prompts.py` (the committed fixture uses public subjects only).

## Task 2: generation runner (owner: \_\_\_)

You run every model under test on all 1,000 prompts (public and held out) and write clean poem records (Step 3 above); your runner must be resumable, because long runs will crash.

**Inputs:** `data/prompts/*.jsonl` (start with `data/fixtures/prompts_sample.jsonl`), `config/models.yaml`. **Outputs:** `data/fixtures/generations_sample.jsonl`, `data/generations/{model}.jsonl`, a run log per model.

**Functions to implement**

```python
# src/collapse/generate/adapters.py
class ChatClient:                                     # wraps any OpenAI-compatible endpoint (vLLM, Ollama, hosted)
    def __init__(self, base_url: str, api_key: str, model: str): ...
    def complete(self, prompt: str, temperature: float, top_p: float, max_tokens: int, system: str | None) -> str: ...

# src/collapse/generate/parse.py
def split_title(raw: str) -> tuple[str | None, str]:  # -> (title, body)
def clean_body(body: str) -> str:                    # strip markdown, quotes, chatter like "Here is your poem:"
def classify(raw: str, body: str, finish_reason: str) -> str:   # ok | empty | truncated | error

# src/collapse/generate/runner.py
def run_model(model_cfg: dict, prompts: list[dict], out_path: str, seed=42) -> None:
    # skips prompt_ids already in out_path (resume); retries API errors with tenacity;
    # appends one record per prompt in format 2;
    # sends model_cfg["system_prompt"] on every call: client.complete(..., system=model_cfg["system_prompt"])
```

**Title rule (`split_title`) \[added\]:** strip leading and trailing blank lines. If line 1 starts with "Title:", or is wrapped in `**...**` or `#`, or is at most 8 words and followed by a blank line, it is the title. Otherwise `title = None`. Remove markdown markers from the title.

**Chatter rule (`clean_body`):** drop a first line that addresses the user ("Here is...", "Sure!", "Certainly") and a last line that offers more help. Keep everything else verbatim, including line breaks.

**`models.yaml` example**

```yaml
system_prompt: "Reply with only the poem, and give it a title. ..."   # one fixed line for every model (Step 3)
max_tokens: 600
models:
  - name: llama-3.1-8b-instruct
    base_url: http://localhost:8000/v1
    temperature: 0.7            # model's recommended default; record it
    top_p: 0.9
  - name: qwen2.5-7b-instruct
    base_url: http://localhost:8001/v1
    temperature: 0.7
    top_p: 0.8
```

Pick 3 to 5 models from different families and at least two sizes within one family, mirroring the original's comparison of size vs. training method. Fill in the exact model names your team can serve.

**Steps**

- [ ] Hour one: produce `generations_sample.jsonl` (about 60 poems in format 2), quickly, from any model or public-domain poems, so Tasks 3 and 4 can start.
- [ ] Build the adapter and test it against one local model.
- [ ] Implement parsing and hand-check 30 parsed outputs (title split, chatter removal).
- [ ] Run all models on the 20-prompt sample; share results; fix parsing issues.
- [ ] Full run: 1,000 prompts × each model. Log tokens, time and failures.
- [ ] Re-run `empty`/`truncated` rows once (e.g., with higher `max_tokens`); keep the final status.

**Done when:** each model file has 1,000 rows, at least 97% `ok`, sampling settings recorded on every row, parsing hand-checked. Tests: `test_parse.py` with tricky cases (title in bold, no title, chatter lines, truncated output) and a resume test.

## Task 3: lexical measures 1 to 9 (owner: \_\_\_)

You implement every Step 4 measure (1 to 9, including rhyme laziness, which moved here from Task 4) as pure functions over generation records, and you build on the fixture file until real poems arrive.

**Inputs:** `data/fixtures/generations_sample.jsonl`, then `data/generations/{model}.jsonl`. **Outputs:** sections `word_share`, `openings`, `titles`, `self_similarity`, `vocab`, `phrases`, `cross_subject`, `rhyme`, `adherence` of `data/scores/{model}.metrics.json` (format 3).

**Running it**

```bash
python scripts/score.py --generations data/fixtures/generations_sample.jsonl --out data/scores
python scripts/score.py --only metrics rhyme adherence     # Task 3's sections only
```

`score.py` stages, in order: `metrics`, `rhyme`, `adherence`, `baseline`, `ci`, then the cross-model `vocab` pass. Stages whose functions aren't implemented are reported as skipped. Each stage prints its run time; `--B` sets the number of bootstrap resamples (default 1000).

**Files**

| File | Section | Notes |
| --- | --- | --- |
| `metrics/words.py`, `openings.py`, `titles.py`, `similarity.py`, `vocab.py` | Measures 1 to 5 | Signatures below. `openings` also reports `repeated_share` |
| `metrics/phrases.py` | `phrases` (measure 7) | Recurring 4-grams, counted once per poem |
| `metrics/cross_subject.py` | `cross_subject` (measure 8) | Different-subject vs. same-subject Jaccard, subject words removed |
| `rhyme/rhyme.py` | `rhyme` (measure 6) | Signatures below |
| `metrics/adherence.py` | `adherence` (measure 9) | Form and subject checks, flag |
| `metrics/__init__.py` | — | `compute_all` now also returns `phrases` and `cross_subject` |
| `common/schemas.py` | — | New score keys |
| `tests/test_metrics.py`, the rhyme tests in `tests/test_rhyme_baseline.py` | — | |

**Functions to implement** (all take `ok` rows only; all use `collapse.common.text` for normalization)

```python
# src/collapse/metrics/words.py
def word_share(records: list[dict], top_k=20) -> list[dict]:
    # share of poems whose body contains the word at least once; stopwords and words < 3 letters removed

# src/collapse/metrics/openings.py
def opening(poem: str, n=3) -> str:                  # first n tokens of the body, stopwords KEPT
def opening_stats(records, top_k=10) -> dict:        # {"top": [...], "top1_share": float}

# src/collapse/metrics/titles.py
def title_stats(records, top_k=10) -> dict:          # {"n_titled", "distinct_per_titled", "top"}

# src/collapse/metrics/similarity.py
def jaccard(a: set[str], b: set[str]) -> float:
def self_similarity_by_form(records) -> dict[str, float]:   # mean pairwise Jaccard of content-word sets, per form

# src/collapse/metrics/vocab.py
def top_words(records, k=50) -> list[str]:
def top50_overlap(by_model: dict[str, list[dict]]) -> dict[str, dict[str, float]]:
def overrepresented(model_records, other_records, k=20, min_poems=10) -> list[str]:
```

**Rhyme detection** (measure 6)

```python
# src/collapse/rhyme/rhyme.py
import pronouncing

def line_end_words(poem: str) -> list[str]:          # last token of each non-empty line, normalized

def rhyme_parts(word: str) -> set[str]:
    return {pronouncing.rhyming_part(p) for p in pronouncing.phones_for_word(word)}

def rhymes(a: str, b: str) -> bool:
    if a == b:                                        # repeating a word is not a rhyme
        return False
    pa, pb = rhyme_parts(a), rhyme_parts(b)
    return bool(pa and pb and pa & pb)

def rhyme_pairs(poem: str, window=4) -> list[tuple[str, str]]:
    # pair each line with at most one earlier line: the nearest one within `window` lines that rhymes
    # (AABB and ABAB give 2 pairs, a limerick 3); return sorted (word1, word2) tuples

def rhyme_stats(records, top_frac=0.10) -> dict:
    # rhyming forms only
    # capability_pairs = number of distinct valid pairs across the sample
    # top10pct_share   = occurrences of the most frequent 10% of distinct pairs / all occurrences
    # top_pairs        = 10 most used pairs with counts
    # oov_rate         = share of line-end words missing from the dictionary (report, then skip them)
```

**Definitions \[added\]**

- **Normalization:** titles and openings are compared after `normalize()` (lowercase, punctuation stripped, apostrophes kept), so "In Twilight's Hush," and "in twilight's hush" match.
- **Self-similarity:** with about 100 poems per form, all pairs (about 4,950) are cheap. For larger runs, sample 2,000 pairs with a fixed seed. Only pairs with different `prompt_id`s count, so a bootstrap copy of a poem isn't paired with itself (a copy has Jaccard 1).
- **Cross-subject similarity:** sample up to 5,000 pairs with a fixed seed.
- **Phrases:** see measure 7 in Step 4 (stopword-only and own-subject n-grams dropped).
- **Over-represented words:** rank words by (share in this model + 0.01) ÷ (share in all other models + 0.01), keeping words in at least `min_poems` poems.
- **Cross-model metrics:** `top50_overlap` and `overrepresented` need every model's file, so `score.py` runs them in a second pass after all per-model metrics.

**Steps**

- [ ] Build each function against the fixture; write a test with a known answer for each (the fixture includes planted repeats).
- [ ] Write the `score.py` entry point for your sections: `python scripts/score.py --generations data/generations --out data/scores`.
- [ ] Run on the 20-prompt sample output from Task 2, then on full runs.
- [ ] Hand-check: open 10 poems containing the top word and confirm the counts.
- [ ] Give Task 4 a function `compute_all(records) -> dict` returning your sections, so the bootstrap can call it.
- [ ] Test `rhymes()` on known pairs (light/night yes, light/light no, love/move no, since they only look alike).
- [ ] On the first real run, also open 10 poems containing the top phrase and confirm the counts.

**Known issues and open decisions**

1. **The subject check is too strict.** On the old 8-poem fixture it passed 2 of 7 poems, because good poems allude to their subject (the umbrella poem never said "umbrella"; the kitchen poem talked about a kettle and bread). Decide whether to lower its threshold, treat it as informational only, or accept a non-lexical check. Until then, read `subject_rate` as a lower bound.
2. **Re-check against the expanded fixture.** The old 8-poem fixture (one poem per form, one model) left `self_similarity`, `same_subject_mean_jaccard` and `vocab` empty. The fixture now has 60 poems from 2 models, 3 per form per model and 10 subjects in two forms, so all three can be tested. All 58 `ok` poems pass the form line counts and rhyme check; one haiku line has a word missing from the dictionary ("peepers"), which exercises the skip rule.
3. **Bootstrap cost (resolved):** `compute_all` now also runs phrases and cross-subject similarity, so each resample is slower. Task 4 computes every number from one `compute_all` call per resample and caches `normalize`; see Task 4 for the timing.

**Done when:** all nine sections present in every model's score file, tests pass, results hand-checked, runtime under a few minutes per model.

## Task 4: random baseline, bootstrap and report (owner: \_\_\_)

You implement the random baseline, the confidence intervals and the final report (Step 5 above); you own the deliverable judges see, so start the report skeleton early. Rhyme laziness (measure 6) is built by Task 3: use its `rhyme_stats`, don't reimplement it.

**Inputs:** generation files (fixture first), Task 3's `compute_all(records)` and `rhyme_stats(records)`. **Outputs:** sections `baseline`, `ci` in each score file; `reports/report.md` with figures in `reports/figures/`.

**Random baseline \[added\]**

```python
# src/collapse/baseline/shuffle.py
def shuffled_corpus(records, seed=42) -> list[dict]:
    # pool every body token of this model's poems, shuffle, refill each line to its original length;
    # do the same for titles; keep form and subject fields
```

Run `compute_all` and `rhyme_stats` on the shuffled corpus and store the headline numbers under `baseline`. Expect much lower opening and title concentration than the real poems; if a model isn't clearly above it on a measure, say so in the report.

**Bootstrap**

```python
# src/collapse/report/bootstrap.py
def bootstrap_cis(records, scalars_fn, B=1000, seed=42, alpha=0.05) -> dict[str, tuple[float, float]]:
    # resample records with replacement B times; call scalars_fn once per resample and return
    # the 2.5th and 97.5th percentiles of every scalar it returns
def bootstrap_ci(records, metric_fn, B=1000, seed=42, alpha=0.05) -> tuple[float, float]:
    # one scalar; a thin wrapper around bootstrap_cis
def headline_scalars(sections) -> dict[str, float]:
    # flattens score sections into the keys of `baseline` and `ci`
```

Compute intervals for every headline scalar from the same resamples, so `compute_all` and `rhyme_stats` run once per resample, not once per number. The keys (from `headline_scalars`) are `word_share_top1`, `opening_top1_share`, `opening_repeated_share`, `distinct_per_titled`, `self_sim_<form>` (one per form), `phrase_top1_share`, `cross_subject_jaccard`, `same_subject_jaccard` and `rhyme_top10pct_share`. `baseline` uses the same keys.

Resample plainly: copies of a poem keep their `prompt_id`, and the measures count repeats and similar pairs only across different `prompt_id`s, so copies don't inflate them (`test_bootstrap_copies_are_not_repeats` checks this on 1,000 poems).

**Speed:** about 0.3 to 0.5 s per resample at 1,000 poems, measured on a made-up corpus with `normalize` cached. That is roughly 25 to 40 minutes for 5 models at B = 1000; run with `--B 200` if that's too slow. (The earlier advice to use B = 200 for self-similarity alone no longer applies, since every number comes from the same pass.)

**Small known shifts:** "top share" numbers move up about 0.003 for a varied model, which is normal when bootstrapping a largest share. `distinct_per_titled` moved up about 0.03 on made-up poems that reused the same titles; check it on the M2 sample.

**Report (`reports/report.md`)**

1. One-paragraph summary of the method, crediting Matthews, plus the scope note (measures collapse, not creativity).
2. The profile table from Step 5, one column per model plus the random baseline, with intervals.
3. Top-10 lists per model: words, openings, titles, rhyme pairs.
4. Figures: share of poems containing each model's top 10 words; top-opening share by model vs. baseline; rhyme capability vs. concentration (one point per model); self-similarity by form.
5. Three or four sentences of findings and limitations (sample size, settings, unanswered questions from the Gaps section).

**Steps**

- [x] Build the shuffle baseline and bootstrap on the fixture, and run `score.py` end to end on it.
- [ ] Write the report skeleton with placeholder numbers by mid-hackathon.
- [ ] Run everything end to end on the 20-prompt sample from Task 2 (M2); check the stage times and the `distinct_per_titled` interval.
- [ ] Full run, fill the report, generate figures, proofread.

**Done when:** baseline and interval sections present for every model; the report builds with one command (`python scripts/build_report.py`); every number in the report traces to a score file.

## Timeline, integration and definition of done

Five checkpoints keep the four tasks in sync; the hours assume a 24-hour hackathon, so scale them to your actual schedule.

| Checkpoint | By (24h event) | Everyone has... |
| --- | --- | --- |
| M0: contracts | Hour 1 | Repo created; `common/` (schemas, io, text) merged; formats 1 to 3 agreed; both fixture files shared |
| M1: modules on fixtures | Hour 6 | Each task's functions passing tests on fixtures; Task 2 serving at least one model |
| M2: end to end on the sample | Hour 9 | 20 sample prompts → poems from every model → full score files → draft report. Fix every interface problem here |
| M3: full run | Hour 16 | 1,000 prompts frozen; all models generated; all score files written |
| M4: report | Hour 22 | Report and figures final; numbers checked; 2 hours of buffer for the submission |

**Who waits on whom:** Task 2 needs Task 1's prompts by M2 (sample) and M3 (full). Task 4's bootstrap needs Task 3's `compute_all` by M2. Before M2, nobody waits: everyone uses fixtures.

**Working rules**

- One branch per task; merge to `main` only with passing tests.
- Changing a data contract needs a message to all four people and a fixture update.
- A 10-minute stand-up at each checkpoint: what's done, what's blocked, what changed.

**Definition of done (whole project)**

- [ ] One command per stage runs cleanly from a fresh clone: `make_prompts.py`, `run_generation.py`, `score.py`, `build_report.py`.
- [ ] Every model has 1,000 poems (at least 97% `ok`) and a complete score file with intervals and baseline.
- [ ] The report shows the profile table, top-10 lists, four figures, and the scope note.
- [ ] The prompt grid, meta-prompt and code are publishable; poems and held-out prompts stay private.
- [ ] Matthews is credited, and the Gaps section's open questions are listed as limitations.

## Gaps in the source and choices made to fill them

The study is unpublished and known only through lecture notes, so nine points are filled by choices of ours; ask Matthews about them before presenting this as a replication.

| Gap in the notes | Choice made here | Question for Matthews |
| --- | --- | --- |
| "A reduced version of a poem in the prompt" | Left out | Was an example poem included in each prompt, and how was it reduced? |
| Which 15 forms and 248 tags | 10 forms and 100 short tags hand-picked from a 230-topic list (Step 1) | Can the form and tag lists be shared? |
| Meta-prompt wording and generator models | Template in Step 2; one generator model | What did the meta-prompt say, and which models wrote the prompts? |
| Special instructions in prompts (one source of variation in the notes) | Left out: prompts name only the form and the subject | Which instructions were added, and did they change how collapsed the poems were? |
| Sampling settings | Each model's defaults, recorded | What temperature and decoding settings were used? |
| System prompt and output format | One fixed line asking for only the poem, with a required title on the first line | Was there a system prompt or output-format instruction, and were titles requested? |
| How self-similarity was measured | Mean pairwise Jaccard within each form | Which similarity measure produced the haiku finding? |
| How the random baseline was built | Word shuffle preserving length | What was the random baseline? |
| How rhyme capability was counted | Distinct valid rhyme pairs across the sample, checked with CMU Pronouncing Dictionary | Which rhyming dictionary, and how was "known" vs. "used" defined? |

**Two smaller points to check:** the notes say models are "overfit on haikus, so they are really quite good at them," which needs clarifying (overfitting usually implies poor generalization); and the title finding covers 200,000 poems out of 1.1 million, possibly a subset of models.

**Scope note:** this recreates the study's measurement of collapse. It doesn't measure creativity, and any write-up should say so.
