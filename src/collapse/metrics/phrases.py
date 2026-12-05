"""Recurring phrases: n-word sequences that repeat across poems anywhere in the body.
Owner: Task 3.

Generalizes measure 2 (openings) to the whole poem: "the weight of", "whispers of the".
"""

from __future__ import annotations

from collections import Counter

from collapse.common.text import STOPWORDS, content_words, tokenize, variants, word_variants
from collapse.metrics.words import poem_key, ranked


def poem_phrases(poem: str, subject: str = "", n: int = 4) -> set[str]:
    """Distinct n-grams of the body (stopwords KEPT, runs across line breaks).

    Dropped: n-grams made only of stopwords ("and in the end" has "end", so it stays;
    "in and of the" goes), and n-grams whose content words all come from the poem's own
    subject (plurals folded), so "frogs" repeating across frog poems isn't counted.
    """
    tokens = tokenize(poem)
    subject_forms = variants(content_words(subject))
    out = set()
    for i in range(len(tokens) - n + 1):
        gram = tokens[i : i + n]
        content = {t for t in gram if t not in STOPWORDS}
        if not content or all(word_variants(t) & subject_forms for t in content):
            continue
        out.add(" ".join(gram))
    return out


def phrase_stats(records: list[dict], n: int = 4, top_k: int = 20) -> dict:
    """{"n": 4, "top": [{"phrase": str, "share": float}], "top_mean_share": float}

    share = poems containing the phrase at least once / all poems. Only phrases found in
    poems with at least 2 different prompt_ids are listed (bootstrap copies of a poem
    aren't repeats). top_mean_share = mean share of the listed phrases (0.0
    when none recur).
    """
    total = len(records)
    counts: Counter = Counter()
    prompts: dict[str, set] = {}
    for i, r in enumerate(records):
        phrases = poem_phrases(r["poem"], r.get("subject", ""), n)
        counts.update(phrases)
        for p in phrases:
            prompts.setdefault(p, set()).add(poem_key(r, i))
    recurring = Counter({p: c for p, c in counts.items() if len(prompts[p]) >= 2})
    top = [{"phrase": p, "share": c / total} for p, c in ranked(recurring)[:top_k]]
    mean = sum(d["share"] for d in top) / len(top) if top else 0.0
    return {"n": n, "top": top, "top_mean_share": mean}
