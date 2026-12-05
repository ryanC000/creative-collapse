"""Turn raw model output into (title, body, status). Owner: Task 2.

Suggested order in the runner:  title, body = split_title(clean_body(raw))
"""

from __future__ import annotations

import re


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
    lines = raw.strip("\r\n").splitlines()
    if not lines:
        return None, ""
    first = lines[0].strip()
    if (first.startswith("Title:") or first.startswith("#")
            or (first.startswith("**") and first.endswith("**"))
            or (len(first.split()) <= 8 and len(lines) > 1 and not lines[1].strip())):
        title = re.sub(r"^Title:\s*", "", first).strip("#* ")
        return title or None, "\n".join(lines[1:]).strip("\r\n")
    return None, "\n".join(lines)


def clean_body(body: str) -> str:
    """Remove chatter and formatting, keep the poem verbatim (line breaks included).

    * drop a first line that addresses the user ("Here is...", "Sure!", "Certainly")
    * drop a last line that offers more help ("Let me know if...")
    * drop markdown code fences and wrapping quotes
    * strip leading/trailing blank lines
    """
    lines = body.strip().splitlines()
    if lines and re.match(r"^(here (?:is|are)\b|sure[!,.:\s]|certainly\b)", lines[0], re.I):
        lines.pop(0)
    if lines and re.match(r"^let me know\b", lines[-1], re.I):
        lines.pop()
    text = "\n".join(line for line in lines if not line.strip().startswith("```")).strip("\r\n")
    if len(text) >= 2 and (text[0], text[-1]) in {('"', '"'), ('“', '”')}:
        text = text[1:-1].strip("\r\n")
    return text


def classify(raw: str, body: str, finish_reason: str | None) -> str:
    """-> "ok" | "empty" | "truncated" | "error".

    finish_reason == "length" -> "truncated"; blank body -> "empty"; otherwise "ok".
    ("error" is set by the runner when the API call itself fails.)
    """
    if finish_reason == "length":
        return "truncated"
    return "ok" if body.strip() else "empty"
