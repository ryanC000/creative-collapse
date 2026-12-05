"""Step 1: the form x subject grid. Owner: Task 1."""

from __future__ import annotations

import random

from collapse import DEFAULT_SEED
from collapse.common.io import load_yaml
from collapse.common.schemas import Pair


def load_forms(path: str) -> list[dict]:
    """Read config/forms.yaml.

    Returns [{"name": "sonnet", "rhyming": True, "aliases": []}, ...] in file order.
    """
    data = load_yaml(path)
    forms = []
    for entry in data["forms"]:
        name = str(entry["name"]).strip()
        if not name:
            raise ValueError(f"{path}: form with an empty name")
        if not isinstance(entry.get("rhyming"), bool):
            raise ValueError(f"{path}: form {name!r} needs rhyming: true/false")
        forms.append({
            "name": name,
            "rhyming": entry["rhyming"],
            "aliases": [str(a).strip() for a in entry.get("aliases") or []],
        })
    _check_unique([f["name"] for f in forms], path, "form")
    return forms


def load_subjects(path: str) -> list[str]:
    """Read config/subjects.yaml -> list of subject strings, in file order."""
    data = load_yaml(path)
    subjects = [str(s).strip() for s in data["subjects"]]
    if any(not s for s in subjects):
        raise ValueError(f"{path}: empty subject")
    _check_unique([s.lower() for s in subjects], path, "subject")
    return subjects


def split_subjects(
    subjects: list[str], heldout_frac: float = 0.2, seed: int = DEFAULT_SEED
) -> tuple[list[str], list[str]]:
    """Split subjects into (public, heldout), reproducibly for a given seed.

    100 subjects with heldout_frac=0.2 -> 80 public, 20 held out. Disjoint; together they
    contain every subject. Both lists keep the input (file) order.
    """
    if not 0 <= heldout_frac <= 1:
        raise ValueError(f"heldout_frac must be in [0, 1], got {heldout_frac}")
    n_heldout = round(len(subjects) * heldout_frac)
    shuffled = list(subjects)
    random.Random(seed).shuffle(shuffled)
    heldout_set = set(shuffled[:n_heldout])
    public = [s for s in subjects if s not in heldout_set]
    heldout = [s for s in subjects if s in heldout_set]
    return public, heldout


def build_grid(forms: list[dict], subjects: list[str]) -> list[dict]:
    """Cross product -> pair records (schemas.Pair):

        {"pair_id": "p0001", "form": "villanelle", "subject": "a broken umbrella", "rhyming": True}

    pair_ids are zero-padded, sequential and unique. len == len(forms) * len(subjects).
    Order: form-major (all subjects for the first form, then the next form).
    """
    n = len(forms) * len(subjects)
    width = max(4, len(str(n)))
    grid = []
    for form in forms:
        for subject in subjects:
            grid.append(Pair(
                pair_id=f"p{len(grid) + 1:0{width}d}",
                form=form["name"],
                subject=subject,
                rhyming=form["rhyming"],
            ).to_dict())
    return grid


def _check_unique(items: list[str], path: str, what: str) -> None:
    seen, dupes = set(), []
    for item in items:
        if item in seen:
            dupes.append(item)
        seen.add(item)
    if dupes:
        raise ValueError(f"{path}: duplicate {what}(s): {dupes}")
