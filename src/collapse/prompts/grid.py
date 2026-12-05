"""Step 1: the form x subject grid. Owner: Task 1."""

from __future__ import annotations

from collapse import DEFAULT_SEED


def load_forms(path: str) -> list[dict]:
    """Read config/forms.yaml.

    Returns [{"name": "sonnet", "rhyming": True, "aliases": []}, ...] in file order.
    """
    raise NotImplementedError("Task 1: load_forms")


def load_subjects(path: str) -> list[str]:
    """Read config/subjects.yaml -> list of subject strings, in file order."""
    raise NotImplementedError("Task 1: load_subjects")


def split_subjects(
    subjects: list[str], heldout_frac: float = 0.2, seed: int = DEFAULT_SEED
) -> tuple[list[str], list[str]]:
    """Split subjects into (public, heldout), reproducibly for a given seed.

    100 subjects with heldout_frac=0.2 -> 80 public, 20 held out. Disjoint; together they
    contain every subject.
    """
    raise NotImplementedError("Task 1: split_subjects")


def build_grid(forms: list[dict], subjects: list[str]) -> list[dict]:
    """Cross product -> pair records (schemas.Pair):

        {"pair_id": "p0001", "form": "villanelle", "subject": "a broken umbrella", "rhyming": True}

    pair_ids are zero-padded, sequential and unique. len == len(forms) * len(subjects).
    """
    raise NotImplementedError("Task 1: build_grid")
