"""Turn raw model output into (title, body, status). Owner: Task 2.

Suggested order in the runner:  title, body = split_title(clean_body(raw))
"""

from __future__ import annotations


def split_title(raw: str) -> tuple[str | None, str]:
    """Return (title, body). Title rule [added]:

    Strip leading and trailing blank lines. Line 1 is the title if it
      * starts with "Title:", or
      * is wrapped in **...** or starts with #, or
      * is at most 8 words AND is followed by a blank line.
    Otherwise title is None and the body is the whole text.
    Remove markdown markers / the "Title:" prefix from the title; strip leading blank
    lines from the body.
    """
    raise NotImplementedError("Task 2: split_title")


def clean_body(body: str) -> str:
    """Remove chatter and formatting, keep the poem verbatim (line breaks included).

    * drop a first line that addresses the user ("Here is...", "Sure!", "Certainly")
    * drop a last line that offers more help ("Let me know if...")
    * drop markdown code fences and wrapping quotes
    * strip leading/trailing blank lines
    """
    raise NotImplementedError("Task 2: clean_body")


def classify(raw: str, body: str, finish_reason: str | None) -> str:
    """-> "ok" | "empty" | "truncated" | "error".

    finish_reason == "length" -> "truncated"; blank body -> "empty"; otherwise "ok".
    ("error" is set by the runner when the API call itself fails.)
    """
    raise NotImplementedError("Task 2: classify")
