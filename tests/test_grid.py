"""Task 1: grid and split (handoff doc: test_grid.py)."""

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
