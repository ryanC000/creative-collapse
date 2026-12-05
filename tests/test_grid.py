"""Task 1: grid and split (handoff doc: test_grid.py)."""

import pytest

from collapse.prompts.grid import build_grid, load_forms, load_subjects, split_subjects
from conftest import CONFIG


def test_load_forms_from_config():
    forms = load_forms(CONFIG / "forms.yaml")
    assert len(forms) == 10
    rhyming = {f["name"] for f in forms if f["rhyming"]}
    assert rhyming == {"sonnet", "rhyming couplets", "limerick", "villanelle", "ballad", "quatrain"}


def test_load_subjects_from_config():
    subjects = load_subjects(CONFIG / "subjects.yaml")
    assert subjects and all(isinstance(s, str) for s in subjects)


def test_build_grid_is_full_cross_product():
    forms = [{"name": n, "rhyming": r} for n, r in [("sonnet", True), ("haiku", False), ("ode", False)]]
    subjects = ["a kettle", "a bridge", "a fern", "a tax form"]
    grid = build_grid(forms, subjects)
    assert len(grid) == 12
    assert len({p["pair_id"] for p in grid}) == 12
    assert {(p["form"], p["subject"]) for p in grid} == {(f["name"], s) for f in forms for s in subjects}
    assert all(p["rhyming"] == (p["form"] == "sonnet") for p in grid)


def test_split_sizes_and_disjoint():
    subjects = [f"subject {i}" for i in range(100)]
    public, heldout = split_subjects(subjects, heldout_frac=0.2, seed=42)
    assert len(public) == 80 and len(heldout) == 20
    assert set(public).isdisjoint(heldout)
    assert set(public) | set(heldout) == set(subjects)


def test_split_is_reproducible_with_seed():
    subjects = [f"subject {i}" for i in range(100)]
    assert split_subjects(subjects, seed=42) == split_subjects(subjects, seed=42)
    assert split_subjects(subjects, seed=42) != split_subjects(subjects, seed=7)


def test_load_forms_shape_and_aliases():
    forms = load_forms(CONFIG / "forms.yaml")
    assert [f["name"] for f in forms][:3] == ["sonnet", "haiku", "rhyming couplets"]  # file order
    assert all(set(f) == {"name", "rhyming", "aliases"} for f in forms)
    couplets = next(f for f in forms if f["name"] == "rhyming couplets")
    assert "couplets" in couplets["aliases"]


def test_load_forms_rejects_missing_rhyming(tmp_path):
    p = tmp_path / "forms.yaml"
    p.write_text("forms:\n  - name: sonnet\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_forms(p)


def test_load_subjects_rejects_duplicates(tmp_path):
    p = tmp_path / "subjects.yaml"
    p.write_text("subjects:\n  - a kettle\n  - A Kettle\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_subjects(p)


def test_build_grid_pair_ids_are_sequential_and_padded():
    forms = [{"name": "sonnet", "rhyming": True}, {"name": "haiku", "rhyming": False}]
    grid = build_grid(forms, ["a kettle", "a bridge"])
    assert [p["pair_id"] for p in grid] == ["p0001", "p0002", "p0003", "p0004"]
    assert set(grid[0]) == {"pair_id", "form", "subject", "rhyming"}


def test_build_grid_full_size():
    forms = [{"name": f"form {i}", "rhyming": False} for i in range(10)]
    grid = build_grid(forms, [f"subject {i}" for i in range(100)])
    assert len(grid) == 1000 and grid[-1]["pair_id"] == "p1000"


def test_split_keeps_input_order():
    subjects = [f"subject {i:03d}" for i in range(100)]
    public, heldout = split_subjects(subjects, seed=42)
    assert public == sorted(public) and heldout == sorted(heldout)


def test_split_rounds_heldout_count():
    public, heldout = split_subjects([f"s{i}" for i in range(9)], heldout_frac=0.2)
    assert len(heldout) == 2 and len(public) == 7
