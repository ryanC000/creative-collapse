"""Step 2: prompt validation. Owner: Task 1."""

from __future__ import annotations

import re

from collapse.common.text import content_words, normalize, tokenize

# Requests name only the form and the subject, so they are short: "Haiku about salt,
# please." (4 words) up to a polite sentence. The cap also catches added instructions.
MIN_WORDS = 4
MAX_WORDS = 25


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
    return rejection_reason(prompt_text, form, subject, aliases) is None


def rejection_reason(
    prompt_text: str, form: str, subject: str, aliases: tuple[str, ...] = ()
) -> str | None:
    """Why is_valid would reject the prompt: "too_short", "too_long", "no_form" or
    "no_subject" (first failing check), or None if it is valid."""
    n_words = len(prompt_text.split())
    if n_words < MIN_WORDS:
        return "too_short"
    if n_words > MAX_WORDS:
        return "too_long"
    if not names_form(prompt_text, form, aliases):
        return "no_form"
    if not names_subject(prompt_text, subject):
        return "no_subject"
    return None


def names_form(prompt_text: str, form: str, aliases: tuple[str, ...] = ()) -> bool:
    """True if the prompt contains the form name or an alias as whole words."""
    text = normalize(prompt_text)
    for name in (form, *aliases):
        phrase = normalize(name)
        if phrase and re.search(rf"(?<![\w']){re.escape(phrase)}(?![\w])", text):
            return True
    return False


def names_subject(prompt_text: str, subject: str) -> bool:
    """True if the prompt shares at least one content word with the subject, allowing
    singular/plural differences ("frogs" ~ "frog", "potatoes" ~ "potato",
    "firemen" ~ "fireman").

    A subject made only of stopwords or short words (unlikely) must appear as a phrase.
    """
    key_words = set(content_words(subject))
    if not key_words:
        phrase = normalize(subject)
        return bool(phrase) and f" {phrase} " in f" {normalize(prompt_text)} "
    subject_forms = set().union(*(word_variants(w) for w in key_words))
    return any(word_variants(t) & subject_forms for t in tokenize(prompt_text))


def word_variants(word: str) -> set[str]:
    """The word plus the singular forms it could be a plural of. Over-generating is
    harmless here: two words match when their variant sets overlap."""
    out = {word}
    if word.endswith("ies") and len(word) > 4:
        out.add(word[:-3] + "y")          # cities -> city
    if word.endswith("men") and len(word) > 4:
        out.add(word[:-3] + "man")        # firemen -> fireman
    if word.endswith("es") and len(word) > 4:
        out.add(word[:-2])                # potatoes -> potato, boxes -> box
    if word.endswith("s") and not word.endswith(("ss", "us", "is")) and len(word) > 3:
        out.add(word[:-1])                # frogs -> frog, shoes -> shoe
    return out


def dedupe(prompts: list[dict]) -> list[dict]:
    """Drop prompt records whose prompt_text exactly matches an earlier one (keep the first)."""
    seen: set[str] = set()
    kept = []
    for p in prompts:
        if p["prompt_text"] not in seen:
            seen.add(p["prompt_text"])
            kept.append(p)
    return kept
