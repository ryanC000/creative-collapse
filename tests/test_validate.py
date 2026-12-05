"""Task 1: prompt validation and meta-prompt (handoff doc: test_validate.py)."""

from collections import Counter

import pytest

from collapse.generate.adapters import Completion
from collapse.prompts.metaprompt import (
    assign_generators,
    clean_request,
    generate_prompt,
    render_metaprompt,
)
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


# --- is_valid edge cases -------------------------------------------------------------

def test_form_match_is_case_insensitive():
    assert is_valid("VILLANELLE please, about a broken umbrella left by the door.",
                    "villanelle", "a broken umbrella")


def test_form_must_be_a_whole_word():
    # "ode" must not match inside "code" or "episode"
    assert not is_valid("Write a poem in code about a broken umbrella from the last episode.",
                        "ode", "a broken umbrella")
    assert is_valid("Write an ode, please, about a broken umbrella from last winter.",
                    "ode", "a broken umbrella")


def test_multiword_form_and_hyphenated_alias():
    assert is_valid("Something in free verse about a ferry crossing at night, nothing fancy.",
                    "free verse", "a ferry crossing")
    assert is_valid("A free-verse piece about a ferry crossing, short and quiet, please.",
                    "free verse", "a ferry crossing", aliases=("free-verse",))


def test_form_followed_by_possessive_or_punctuation():
    assert is_valid("Give the sonnet's volta to the cracked phone screen, if you can manage it.",
                    "sonnet", "a cracked phone screen")
    assert is_valid("Haiku: a subway platform, early morning, nobody around at all.",
                    "haiku", "a subway platform")


def test_alias_not_in_aliases_is_rejected():
    assert not is_valid("Write me some couplets about my grandmother's kitchen, please, warm and plain.",
                        "rhyming couplets", "a grandmother's kitchen")


def test_one_subject_word_is_enough():
    assert is_valid("Write a sonnet about an umbrella that has seen better days, please.",
                    "sonnet", "a broken umbrella")


def test_subject_stopwords_do_not_count():
    # shares only "a" with the subject
    assert not is_valid("Write a sonnet about a garden gate that squeaks in the wind.",
                        "sonnet", "a broken umbrella")


def test_length_boundaries_inclusive():
    four = "Villanelle about frogs, please."
    assert len(four.split()) == 4 and is_valid(four, "villanelle", "frogs")
    three = "Villanelle about frogs."
    assert len(three.split()) == 3 and not is_valid(three, "villanelle", "frogs")
    cap = "Write a villanelle about frogs " + "please " * 20
    assert len(cap.split()) == 25 and is_valid(cap, "villanelle", "frogs")
    assert not is_valid(cap + "now", "villanelle", "frogs")


@pytest.mark.parametrize("text, form, subject", [
    ("Write a haiku about salt.", "haiku", "salt"),
    ("Can you write me a sonnet about dogs?", "sonnet", "dogs"),
    ("Frogs - could I get a villanelle about them?", "villanelle", "frogs"),
])
def test_simple_requests_are_valid(text, form, subject):
    assert is_valid(text, form, subject)


def test_metaprompt_asks_for_form_and_subject_only():
    text = render_metaprompt("villanelle", "frogs")
    assert "special instruction" not in text
    assert "Mention only the form and the subject" in text


def test_dedupe_is_exact_match_only():
    rows = [{"prompt_id": "q1", "prompt_text": "Same"}, {"prompt_id": "q2", "prompt_text": "same"}]
    assert len(dedupe(rows)) == 2


# --- meta-prompt and generator calls -------------------------------------------------

class FakeClient:
    """Stands in for ChatClient: records calls, returns canned text."""

    def __init__(self, text):
        self.text, self.calls = text, []

    def complete(self, prompt, temperature, top_p, max_tokens, system=None):
        self.calls.append(dict(prompt=prompt, temperature=temperature, top_p=top_p,
                               max_tokens=max_tokens, system=system))
        return Completion(text=self.text, finish_reason="stop")


PAIR = {"pair_id": "p0001", "form": "villanelle", "subject": "a broken umbrella", "rhyming": True}


def test_generate_prompt_sends_metaprompt_and_settings():
    client = FakeClient('  "Could you write a villanelle about a broken umbrella?"  ')
    gen = {"name": "g", "temperature": 0.9, "top_p": 0.95, "max_tokens": 150}
    assert generate_prompt(PAIR, gen, client) == "Could you write a villanelle about a broken umbrella?"
    call = client.calls[0]
    assert call["prompt"] == render_metaprompt("villanelle", "a broken umbrella")
    assert (call["temperature"], call["top_p"], call["max_tokens"]) == (0.9, 0.95, 150)


def test_generate_prompt_uses_defaults_when_generator_has_no_settings():
    client = FakeClient("x")
    generate_prompt(PAIR, {"name": "g"}, client)
    assert client.calls[0]["temperature"] == 1.0 and client.calls[0]["max_tokens"] == 200


@pytest.mark.parametrize("raw, expected", [
    ("Write me a haiku about rain.", "Write me a haiku about rain."),
    ('"Write me a haiku about rain."', "Write me a haiku about rain."),
    ("“Write me a haiku about rain.”", "Write me a haiku about rain."),
    ("Here's a request:\n\nWrite me a haiku about rain.", "Write me a haiku about rain."),
    ("Sure! Here is one:\nWrite me a haiku about rain.", "Write me a haiku about rain."),
    ("Request: Write me a haiku about rain.", "Write me a haiku about rain."),
    ("**Write me a haiku about rain.**", "Write me a haiku about rain."),
    ("<think>The user wants...</think>\nWrite me a haiku about rain.", "Write me a haiku about rain."),
    ("Write me a haiku about rain.\n\nLet me know if you'd like another!", "Write me a haiku about rain."),
    ("Write me a haiku\nabout rain.", "Write me a haiku about rain."),
    ("<think>never closed", ""),
    ("", ""),
])
def test_clean_request(raw, expected):
    assert clean_request(raw) == expected


def test_assign_generators_uneven_split_is_within_one():
    pairs = [{"pair_id": f"p{i}"} for i in range(1000)]
    gens = [{"name": n} for n in "abc"]
    counts = Counter(g["name"] for _, g in assign_generators(pairs, gens))
    assert sorted(counts.values()) == [333, 333, 334]


def test_assign_generators_order_depends_on_seed():
    pairs = [{"pair_id": f"p{i}"} for i in range(30)]
    gens = [{"name": n} for n in "abc"]
    names = lambda seed: [g["name"] for _, g in assign_generators(pairs, gens, seed=seed)]
    assert names(42) != names(7)


def test_assign_generators_needs_a_generator():
    with pytest.raises(ValueError):
        assign_generators([{"pair_id": "p1"}], [])


@pytest.mark.parametrize("prompt, subject", [
    ("Could you write me a haiku about a frog sitting by the pond?", "frogs"),
    ("Could you write me a haiku about the frogs singing by the pond?", "frog"),
    ("Write a haiku about a single potato left in the bag, please.", "potatoes"),
    ("Write a haiku about a pair of muddy shoes by the back door.", "shoes"),
    ("Write a haiku about a fireman coming home after a long shift.", "firemen"),
    ("Write a haiku about a city waking up on a Monday morning.", "cities"),
    ("Write a haiku about the boxes stacked up in my old garage.", "box"),
])
def test_subject_matches_singular_and_plural(prompt, subject):
    assert is_valid(prompt, "haiku", subject)


@pytest.mark.parametrize("prompt, subject", [
    ("Write a haiku about a quiet game of checkers in the park.", "chess"),
    ("Write a haiku about the long bus ride home from school today.", "us"),
    ("Write a haiku about an old shoemaker and his wooden bench.", "shoes"),
])
def test_subject_variants_do_not_overmatch(prompt, subject):
    assert not is_valid(prompt, "haiku", subject)
