"""Record formats that connect the four tasks (handoff doc: 'Implementation: data contracts').

Modules pass records around as plain dicts (that is what read_jsonl returns). Use these
dataclasses to *build* records and to *validate* dicts at module boundaries:

    rec = Generation(...).to_dict()          # build
    Generation.from_dict(row)                # validate (raises ValueError on a bad row)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any, Iterable

STATUSES = ("ok", "empty", "truncated", "error")
SPLITS = ("public", "heldout")


class _Record:
    """Strict dict <-> dataclass conversion: missing or unknown keys raise ValueError."""

    @classmethod
    def from_dict(cls, d: dict[str, Any]):
        names = {f.name for f in fields(cls)}  # type: ignore[arg-type]
        missing = names - d.keys()
        extra = d.keys() - names
        if missing or extra:
            raise ValueError(
                f"{cls.__name__}: missing keys {sorted(missing)}, unknown keys {sorted(extra)}"
            )
        return cls(**d)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)  # type: ignore[call-overload]


@dataclass
class Pair(_Record):
    """Step 1: one cell of the form x subject grid."""

    pair_id: str  # "p0001"
    form: str
    subject: str
    rhyming: bool


@dataclass
class Prompt(_Record):
    """Format 1: data/prompts/prompts_{public,heldout}.jsonl (written by Task 1)."""

    prompt_id: str  # "q0001"
    pair_id: str
    form: str
    subject: str
    rhyming: bool
    generator_model: str
    prompt_text: str
    split: str  # "public" | "heldout"

    def __post_init__(self) -> None:
        if self.split not in SPLITS:
            raise ValueError(f"split must be one of {SPLITS}, got {self.split!r}")


@dataclass
class Generation(_Record):
    """Format 2: data/generations/{model}.jsonl (written by Task 2).

    `poem` is the body only, lines separated by "\\n". `title` is None when the poem has
    none. Scoring uses status == "ok" rows only (see ok_only).
    """

    prompt_id: str
    pair_id: str
    form: str
    subject: str
    rhyming: bool
    model: str
    temperature: float | None  # None = omitted; provider default not measured
    top_p: float | None
    title: str | None
    poem: str
    raw_output: str
    status: str  # "ok" | "empty" | "truncated" | "error"
    timestamp: str  # ISO 8601 UTC, e.g. "2026-12-06T14:02:11Z"

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}, got {self.status!r}")


# Format 3: data/scores/{model}.metrics.json. Top-level keys and who writes them.
SCORE_KEYS_TASK3 = (
    "word_share", "openings", "titles", "self_similarity", "vocab",
    "phrases", "cross_subject", "rhyme", "adherence",
)
SCORE_KEYS_TASK4 = ("baseline", "ci")
SCORE_KEYS = ("model", "n_poems", *SCORE_KEYS_TASK3, *SCORE_KEYS_TASK4)


def ok_only(records: Iterable[dict]) -> list[dict]:
    """Keep the rows scoring is allowed to use."""
    return [r for r in records if r.get("status") == "ok"]
