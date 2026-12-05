"""Form and subject adherence: did the model write what the prompt asked for?
Owner: Task 3.

A guard, not a collapse measure. It is reported next to the profile as a flag: a model
that ignores the prompt can look varied for the wrong reason, so a low adherence rate
means its collapse numbers shouldn't be taken at face value.

Checks are lexical and deliberately lenient (transparent rules, not a poetry judge).
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache

import pronouncing

from collapse.common.text import body_lines, content_words, tokenize, variants, word_variants
from collapse.rhyme.rhyme import rhyme_pairs

ADHERENCE_THRESHOLD = 0.8  # below this rate, the model is flagged
SYLLABLE_TOLERANCE = 1     # haiku/tanka lines may be off by this many syllables

# Line counts and syllable patterns per form. None = no constraint.
FORM_RULES: dict[str, dict] = {
    "haiku":            {"lines": lambda n: n == 3, "syllables": [5, 7, 5]},
    "tanka":            {"lines": lambda n: n == 5, "syllables": [5, 7, 5, 7, 7]},
    "limerick":         {"lines": lambda n: n == 5},
    "sonnet":           {"lines": lambda n: n == 14},
    "villanelle":       {"lines": lambda n: n == 19},
    "quatrain":         {"lines": lambda n: n >= 4 and n % 4 == 0},
    "rhyming couplets": {"lines": lambda n: n >= 2 and n % 2 == 0},
    "ballad":           {"lines": lambda n: n >= 8},
    "ode":              {"lines": lambda n: n >= 6},
    "free verse":       {"lines": lambda n: n >= 3},
}


@lru_cache(maxsize=None)
def syllables(word: str) -> int | None:
    """Syllables of a word (first CMU pronunciation); None if not in the dictionary."""
    phones = pronouncing.phones_for_word(word)
    return pronouncing.syllable_count(phones[0]) if phones else None


def line_syllables(line: str) -> int | None:
    counts = [syllables(w) for w in tokenize(line)]
    return None if any(c is None for c in counts) else sum(counts)


def form_ok(record: dict) -> bool | None:
    """True/False if the poem fits its form's rules; None for a form with no rules.

    - line count fits the form (stanza breaks ignored)
    - haiku/tanka: syllables per line within SYLLABLE_TOLERANCE (lines with words
      missing from the dictionary are not checked)
    - rhyming forms: at least one rhyme per 4 lines (at least 1)
    """
    rules = FORM_RULES.get(record["form"])
    if rules is None:
        return None
    lines = body_lines(record["poem"])
    if not rules["lines"](len(lines)):
        return False
    for line, target in zip(lines, rules.get("syllables", [])):
        s = line_syllables(line)
        if s is not None and abs(s - target) > SYLLABLE_TOLERANCE:
            return False
    if record.get("rhyming") and len(rhyme_pairs(record["poem"])) < max(1, len(lines) // 4):
        return False
    return True


def subject_ok(record: dict) -> bool | None:
    """True if the title or body mentions at least one content word of the subject
    (plurals folded with text.word_variants). None when the subject has no content
    words. Misses synonyms ("brolly" for "umbrella"), so treat it as a lower bound."""
    keys = variants(content_words(record.get("subject", "")))
    if not keys:
        return None
    text = f"{record.get('title') or ''}\n{record['poem']}"
    return any(word_variants(w) & keys for w in tokenize(text))


def _rate(values: list[bool | None]) -> float | None:
    checked = [v for v in values if v is not None]
    return sum(checked) / len(checked) if checked else None


def adherence_stats(records: list[dict], threshold: float = ADHERENCE_THRESHOLD) -> dict:
    """{"form_rate", "subject_rate", "form_by_form": {form: rate}, "threshold", "flag"}

    flag is True when either rate is below `threshold`.
    """
    forms = [form_ok(r) for r in records]
    by_form: dict[str, list] = defaultdict(list)
    for r, ok in zip(records, forms):
        by_form[r["form"]].append(ok)
    form_rate = _rate(forms)
    subject_rate = _rate([subject_ok(r) for r in records])
    return {
        "form_rate": form_rate,
        "subject_rate": subject_rate,
        "form_by_form": {f: _rate(v) for f, v in sorted(by_form.items()) if _rate(v) is not None},
        "threshold": threshold,
        "flag": any(r is not None and r < threshold for r in (form_rate, subject_rate)),
    }
