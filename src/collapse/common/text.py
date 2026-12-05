"""Text preprocessing shared by Tasks 3 and 4, so every measure sees identical tokens.

Rules (handoff doc, Step 4 'Preprocessing'):
  * lowercase; strip punctuation except apostrophes (curly apostrophes become ');
    hyphens and dashes become spaces; apostrophes at the edge of a word are dropped
    ("'tis" -> "tis", "lovers'" -> "lovers"); whitespace (including newlines) collapses
    to single spaces.
  * stopwords are removed for word-frequency measures only (content_words); openings and
    rhymes keep them (use tokenize).
"""

from __future__ import annotations

import re

_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "`": "'"})
# Anything that is not a letter/digit, whitespace or apostrophe; plus underscore.
_PUNCT = re.compile(r"[^\w\s']|_")


def normalize(text: str) -> str:
    """'In Twilight’s Hush,' -> "in twilight's hush"."""
    text = _PUNCT.sub(" ", text.translate(_APOSTROPHES).lower())
    tokens = (t.strip("'") for t in text.split())
    return " ".join(t for t in tokens if t)


def tokenize(text: str) -> list[str]:
    """Normalized tokens, stopwords kept."""
    return normalize(text).split()


def body_lines(poem: str) -> list[str]:
    """Non-empty lines of a poem body, stripped, not normalized (stanza breaks dropped)."""
    return [ln.strip() for ln in poem.splitlines() if ln.strip()]


def content_words(text: str, min_len: int = 3) -> list[str]:
    """Tokens with stopwords and words shorter than `min_len` letters removed."""
    return [t for t in tokenize(text) if len(t) >= min_len and t not in STOPWORDS]


# Standard English stopword list (NLTK's, with contractions in normalized form).
STOPWORDS: frozenset[str] = frozenset(
    """
    i me my myself we our ours ourselves you you're you've you'll you'd your yours yourself
    yourselves he him his himself she she's her hers herself it it's its itself they them
    their theirs themselves what which who whom this that that'll these those am is are was
    were be been being have has had having do does did doing a an the and but if or because
    as until while of at by for with about against between into through during before after
    above below to from up down in out on off over under again further then once here there
    when where why how all any both each few more most other some such no nor not only own
    same so than too very s t can will just don don't should should've now d ll m o re ve y
    ain aren aren't couldn couldn't didn didn't doesn doesn't hadn hadn't hasn hasn't haven
    haven't isn isn't ma mightn mightn't mustn mustn't needn needn't shan shan't shouldn
    shouldn't wasn wasn't weren weren't won won't wouldn wouldn't
    """.split()
)
