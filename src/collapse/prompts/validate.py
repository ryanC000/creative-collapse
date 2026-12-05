"""Step 2: prompt validation. Owner: Task 1."""

from __future__ import annotations

MIN_WORDS = 8
MAX_WORDS = 80


def is_valid(prompt_text: str, form: str, subject: str, aliases: tuple[str, ...] = ()) -> bool:
    """A prompt is valid when all of these hold:

    * it names the form, or one of its accepted `aliases` (e.g. "couplets" for
      "rhyming couplets"; aliases live in config/forms.yaml), case-insensitively;
    * it contains at least one non-stopword from the subject
      (use collapse.common.text.content_words);
    * it is MIN_WORDS to MAX_WORDS words long.
    """
    raise NotImplementedError("Task 1: is_valid")


def dedupe(prompts: list[dict]) -> list[dict]:
    """Drop prompt records whose prompt_text exactly matches an earlier one (keep the first)."""
    raise NotImplementedError("Task 1: dedupe")
