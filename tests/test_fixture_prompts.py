"""Task 1: the committed config and prompt fixture agree with the real pipeline.

The fixture is public, so it must use public subjects only, and its split labels must
match grid.split_subjects. Editing or reordering config/subjects.yaml can move a subject
into the held-out set; these tests catch that.
"""

from collections import Counter

from collapse.common.io import read_jsonl
from collapse.prompts.grid import load_forms, load_subjects, split_subjects
from collapse.prompts.validate import is_valid
from conftest import CONFIG, FIXTURES

FORMS = {f["name"]: f for f in load_forms(CONFIG / "forms.yaml")}
SUBJECTS = load_subjects(CONFIG / "subjects.yaml")
PUBLIC, HELDOUT = split_subjects(SUBJECTS)
ROWS = read_jsonl(FIXTURES / "prompts_sample.jsonl")


def test_subject_list_is_full_size():
    assert len(SUBJECTS) == 100 and len(PUBLIC) == 80 and len(HELDOUT) == 20


def test_fixture_has_20_prompts_covering_every_form():
    assert len(ROWS) == 20
    assert set(Counter(r["form"] for r in ROWS)) == set(FORMS)


def test_fixture_uses_public_subjects_only():
    for r in ROWS:
        assert r["subject"] in SUBJECTS, r["subject"]
        assert r["subject"] not in HELDOUT, f"held-out subject leaked into fixture: {r['subject']}"
        assert r["split"] == "public"


def test_fixture_forms_and_rhyming_match_config():
    for r in ROWS:
        assert r["rhyming"] == FORMS[r["form"]]["rhyming"], r["prompt_id"]


def test_fixture_prompts_pass_validation():
    for r in ROWS:
        aliases = tuple(FORMS[r["form"]]["aliases"])
        assert is_valid(r["prompt_text"], r["form"], r["subject"], aliases), r["prompt_text"]
