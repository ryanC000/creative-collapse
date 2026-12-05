"""Task 3: lexical measures 1-5 and 7-9 (Step 4). Owner: ___

Every function takes generation records (dicts, format 2) that are already filtered to
status == "ok", and uses collapse.common.text for all normalization.
"""

from __future__ import annotations

from collapse.metrics.cross_subject import cross_subject_similarity
from collapse.metrics.openings import opening_stats
from collapse.metrics.phrases import phrase_stats
from collapse.metrics.similarity import self_similarity_by_form
from collapse.metrics.titles import title_stats
from collapse.metrics.words import word_share


def compute_all(records: list[dict]) -> dict:
    """Per-model sections of the score file (format 3). Task 4's bootstrap calls this.

    The `vocab` section is cross-model, so scripts/score.py computes it in a second pass.
    `rhyme` and `adherence` are added by scripts/score.py (adherence isn't bootstrapped).
    """
    return {
        "word_share": {"top": word_share(records)},
        "openings": opening_stats(records),
        "titles": title_stats(records),
        "self_similarity": {"by_form": self_similarity_by_form(records)},
        "phrases": phrase_stats(records),
        "cross_subject": cross_subject_similarity(records),
    }
