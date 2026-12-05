"""Step 2: prompt validation. Owner: Task 1."""

from __future__ import annotations

import re

from collapse.common.text import content_words, normalize, tokenize

MIN_WORDS = 8
MAX_WORDS = 80


def is_valid(prompt_text: str, form: str, subject: str, aliases: tuple[str, ...] = ()) -> bool:
    """A prompt is valid when all of these hold:

    * it names the form, or one of its accepted `aliases` (e.g. "couplets" for
      "rhyming couplets"; aliases live in config/forms.yaml), case-insensitively;
    * it contains at least one non-stopword from the subject
      (use collapse.common.text.content_words);
    * it is MIN_WORDS to MAX_WORDS words long.

    Form names match whole words only, after normalization ("ode" does not match "code";
    "free-verse" matches "free verse").
    """
    if not MIN_WORDS <= len(prompt_text.split()) <= MAX_WORDS:
        return False
    return names_form(prompt_text, form, aliases) and names_subject(prompt_text, subject)


def names_form(prompt_text: str, form: str, aliases: tuple[str, ...] = ()) -> bool:
    """True if the prompt contains the form name or an alias as whole words."""
    text = normalize(prompt_text)
    for name in (form, *aliases):
        phrase = normalize(name)
        if phrase and re.search(rf"(?<![\w']){re.escape(phrase)}(?![\w])", text):
            return True
    return False


def names_subject(prompt_text: str, subject: str) -> bool:
    """True if the prompt shares at least one content word with the subject.

    A subject made only of stopwords or short words (unlikely) must appear as a phrase.
    """
    key_words = set(content_words(subject))
    if not key_words:
        phrase = normalize(subject)
        return bool(phrase) and f" {phrase} " in f" {normalize(prompt_text)} "
    return bool(key_words & set(tokenize(prompt_text)))


def dedupe(prompts: list[dict]) -> list[dict]:
    """Drop prompt records whose prompt_text exactly matches an earlier one (keep the first)."""
    seen: set[str] = set()
    kept = []
    for p in prompts:
        if p["prompt_text"] not in seen:
            seen.add(p["prompt_text"])
            kept.append(p)
    return kept
