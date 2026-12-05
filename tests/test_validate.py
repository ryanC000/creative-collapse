"""Task 1: prompt validation and meta-prompt (handoff doc: test_validate.py)."""

from collections import Counter

from collapse.prompts.metaprompt import assign_generators, render_metaprompt
from collapse.prompts.validate import dedupe, is_valid


def test_valid_prompt():
    assert is_valid("Could you write me a villanelle about a broken umbrella? Keep it wistful.",
                    "villanelle", "a broken umbrella")


def test_missing_form_is_invalid():
    assert not is_valid("Could you write me a poem about a broken umbrella? Keep it wistful.",
                        "villanelle", "a broken umbrella")


def test_missing_subject_is_invalid():
    assert not is_valid("Could you write me a villanelle about the sea? Keep it wistful please.",
                        "villanelle", "a broken umbrella")


def test_alias_accepted():
    assert is_valid("Write me some couplets about my grandmother's kitchen, please, warm and plain.",
                    "rhyming couplets", "a grandmother's kitchen", aliases=("couplets",))


def test_length_bounds():
    assert not is_valid("Villanelle: broken umbrella.", "villanelle", "a broken umbrella")
    long = "Write a villanelle about a broken umbrella " + "please " * 80
    assert not is_valid(long, "villanelle", "a broken umbrella")


def test_dedupe_keeps_first_exact_duplicate():
    rows = [{"prompt_id": "q1", "prompt_text": "same"}, {"prompt_id": "q2", "prompt_text": "same"},
            {"prompt_id": "q3", "prompt_text": "other"}]
    assert [r["prompt_id"] for r in dedupe(rows)] == ["q1", "q3"]


def test_render_metaprompt_fills_form_and_subject():
    text = render_metaprompt("villanelle", "a broken umbrella")
    assert "villanelle" in text and "a broken umbrella" in text and "{" not in text


def test_assign_generators_is_balanced_and_seeded():
    pairs = [{"pair_id": f"p{i}"} for i in range(9)]
    gens = [{"name": n} for n in "abc"]
    out = assign_generators(pairs, gens, seed=42)
    assert [p["pair_id"] for p, _ in out] == [p["pair_id"] for p in pairs]
    assert Counter(g["name"] for _, g in out) == {"a": 3, "b": 3, "c": 3}
    assert out == assign_generators(pairs, gens, seed=42)
