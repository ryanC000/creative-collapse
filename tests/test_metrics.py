"""Task 3: measures 1-5 and 7-9, each with a known answer (rhyme, measure 6, is in test_rhyme_baseline.py)."""

import pytest

from collapse.common.io import read_jsonl
from collapse.common.schemas import ok_only
from collapse.metrics import compute_all
from collapse.metrics.adherence import adherence_stats, form_ok, subject_ok
from collapse.metrics.cross_subject import cross_subject_similarity
from collapse.metrics.openings import opening, opening_stats
from collapse.metrics.phrases import phrase_stats, poem_phrases
from collapse.metrics.similarity import jaccard, self_similarity_by_form
from collapse.metrics.titles import title_stats
from collapse.metrics.vocab import overrepresented, top50_overlap, top_words
from collapse.metrics.words import word_share
from conftest import FIXTURES, gen


# --- 1. recurring words -----------------------------------------------------------------

def test_word_share_counts_once_per_poem():
    recs = [gen("the light falls\nlight again"), gen("a light in time"),
            gen("stone, water, light"), gen("time and water and an ox")]
    top = word_share(recs)
    assert top[0] == {"word": "light", "share": 0.75}
    words = {d["word"] for d in top}
    assert {"time", "water", "stone"} <= words
    assert not words & {"the", "and", "in", "an", "ox"}  # stopwords, < 3 letters


# --- 2. openings ------------------------------------------------------------------------

def test_opening_normalized():
    assert opening("In Twilight's Hush, the river sleeps") == "in twilight's hush"


def test_opening_runs_across_lines():
    assert opening("In the\nhush of night") == "in the hush"


def test_opening_stats():
    recs = [gen("In the hush of rain", i=1), gen("In the hush, a bell", i=2),
            gen("in the HUSH we wait", i=3), gen("Morning breaks open", i=4)]
    stats = opening_stats(recs)
    assert stats["top1_share"] == 0.75
    assert stats["top"][0] == {"opening": "in the hush", "share": 0.75}
    assert stats["repeated_share"] == 0.75


def test_opening_copies_are_not_repeats():
    original = gen("In the hush of rain", i=1)
    stats = opening_stats([original, dict(original), gen("Morning breaks", i=2)])
    assert stats["repeated_share"] == 0.0
    assert stats["top1_share"] == pytest.approx(2 / 3)  # shares still count copies


# --- 3. titles --------------------------------------------------------------------------

def test_title_stats():
    recs = [gen("x", title="The Weight of Light", i=1), gen("x", title="the weight of light!", i=2),
            gen("x", title="Rain", i=3), gen("x", title=None, i=4)]
    stats = title_stats(recs)
    assert stats["n_titled"] == 3
    assert stats["distinct_per_titled"] == pytest.approx(2 / 3)
    assert stats["top"][0] == {"title": "the weight of light", "count": 2}


def test_title_copies_are_not_recycled():
    original = gen("x", title="The Weight of Light", i=1)
    stats = title_stats([original, dict(original), gen("x", title="Rain", i=2)])
    assert stats["n_titled"] == 2 and stats["distinct_per_titled"] == 1.0


# --- 4. self-similarity -----------------------------------------------------------------

def test_jaccard():
    assert jaccard({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)
    assert jaccard(set(), set()) == 0.0


def test_self_similarity_by_form():
    recs = [gen("frost on the window", form="haiku", i=1), gen("frost on the window", form="haiku", i=2),
            gen("river stones gather", form="sonnet", i=3), gen("copper kettle hums", form="sonnet", i=4),
            gen("lonely ode poem", form="ode", i=5)]
    sims = self_similarity_by_form(recs)
    assert sims["haiku"] == pytest.approx(1.0)
    assert sims["sonnet"] == pytest.approx(0.0)
    assert "ode" not in sims  # fewer than 2 poems


def test_self_similarity_skips_copies_of_a_poem():
    """A bootstrap resample holds copies (same prompt_id); a copy must not pair with itself."""
    a = gen("river stones gather", form="sonnet", i=1)
    b = gen("copper kettle hums river", form="sonnet", i=2)
    assert self_similarity_by_form([a, a, b, b]) == self_similarity_by_form([a, b])
    assert self_similarity_by_form([a, a]) == {}  # one poem, copied: no pair left


# --- 5. vocabulary ----------------------------------------------------------------------

def test_top_words():
    recs = [gen("ember ember glow"), gen("ember river"), gen("glow ember")]
    assert top_words(recs, k=2) == ["ember", "glow"]


def test_top50_overlap():
    a = [gen("ember glow river")]
    b = [gen("ember glow river")]
    c = [gen("stone moss field")]
    out = top50_overlap({"a": a, "b": b, "c": c})
    assert out["a"]["b"] == pytest.approx(1.0)
    assert out["a"]["c"] == pytest.approx(0.0)
    assert "a" not in out["a"]


def test_overrepresented():
    mine = [gen("ember river"), gen("ember stone"), gen("ember field")]
    others = [gen("river stone"), gen("field river")]
    assert overrepresented(mine, others, k=1, min_poems=2) == ["ember"]


# --- helper for measures 7 to 9 ----------------------------------------------------------


def subj(poem, subject, form="free verse", title=None, i=1):
    r = gen(poem, form=form, title=title, i=i)
    r["subject"] = subject
    return r


# --- 7. recurring phrases ------------------------------------------------------------------

def test_poem_phrases_drops_stopword_only_and_subject_only():
    ph = poem_phrases("a broken umbrella in the wind", subject="a broken umbrella", n=3)
    assert "a broken umbrella" not in ph      # only subject words
    assert "umbrella in the" not in ph        # content words all from the subject
    assert "in the wind" in ph


def test_poem_phrases_folds_subject_plurals():
    ph = poem_phrases("the frog and the frog sang", subject="frogs", n=3)
    assert "the frog and" not in ph and "and the frog" not in ph  # only subject words
    assert "frog sang" not in ph and "the frog sang" in ph


def test_phrase_stats_counts_once_per_poem():
    recs = [subj("the weight of light, the weight of light", "x", i=1),
            subj("I felt the weight of light", "y", i=2), subj("stone and moss", "z", i=3)]
    stats = phrase_stats(recs, n=4)
    assert stats["top"][0] == {"phrase": "the weight of light", "share": pytest.approx(2 / 3)}
    assert all(d["share"] >= 2 / 3 for d in stats["top"])  # singletons dropped


def test_phrase_copies_are_not_repeats():
    original = subj("the weight of light", "x", i=1)
    assert phrase_stats([original, dict(original)], n=4)["top"] == []


# --- 8. cross-subject similarity -----------------------------------------------------------

def test_cross_subject_identical_vs_distinct():
    same = [subj("ember glow river", "kettle", form="ode", i=1),
            subj("ember glow river", "taxes", form="haiku", i=2)]
    assert cross_subject_similarity(same)["mean_jaccard"] == pytest.approx(1.0)
    diff = [subj("ember glow river", "kettle", form="ode", i=1),
            subj("stone moss field", "taxes", form="haiku", i=2)]
    assert cross_subject_similarity(diff)["mean_jaccard"] == pytest.approx(0.0)


def test_cross_subject_ignores_subject_words_and_same_subject_pairs():
    recs = [subj("kettle ember", "kettle", form="ode", i=1),
            subj("kettle ember", "kettle", form="haiku", i=2),
            subj("ember", "lamp", form="sonnet", i=3)]
    out = cross_subject_similarity(recs)
    assert out["n_pairs"] == 2                       # (1,3), (2,3)
    assert out["mean_jaccard"] == pytest.approx(1.0)  # "kettle" removed from 1 and 2
    assert out["same_subject_mean_jaccard"] == pytest.approx(1.0)


def test_cross_subject_removes_plural_subject_words():
    recs = [subj("frog ember", "frogs", form="ode", i=1),
            subj("ember", "lamps", form="haiku", i=2)]
    assert cross_subject_similarity(recs)["mean_jaccard"] == pytest.approx(1.0)


def test_cross_subject_skips_same_form_pairs():
    recs = [subj("ember glow", "kettle", form="haiku", i=1),
            subj("ember glow", "taxes", form="haiku", i=2),   # same form: skipped
            subj("stone moss", "lamp", form="sonnet", i=3),
            subj("stone moss", "lamp", form="sonnet", i=4)]   # same subject AND form
    out = cross_subject_similarity(recs)
    assert out["n_pairs"] == 4                       # (1,3) (1,4) (2,3) (2,4)
    assert out["mean_jaccard"] == pytest.approx(0.0)
    assert out["same_subject_mean_jaccard"] is None  # (3,4) is same form


# --- 9. adherence --------------------------------------------------------------------------

def test_form_ok_line_counts_and_rhyme():
    assert form_ok(gen("an old silent pond\na frog jumps into the pond\nsplash silence again",
                       form="haiku"))
    assert not form_ok(gen("one line only", form="haiku"))
    assert form_ok(gen("The day is bright\nthe sky is light", form="rhyming couplets"))
    assert not form_ok(gen("The day is bright\nthe sky is blue", form="rhyming couplets"))
    assert form_ok(gen("x", form="unknown form")) is None


def test_subject_ok_folds_plurals():
    assert subject_ok(subj("Umbrellas bloom on every street", "a broken umbrella"))
    assert not subject_ok(subj("Rain on the roof", "a broken umbrella"))


def test_adherence_flag():
    recs = [subj("Rain on the roof\nand more rain\nfalling", "a broken umbrella", i=i)
            for i in range(5)]
    stats = adherence_stats(recs, threshold=0.8)
    assert stats["form_rate"] == 1.0 and stats["subject_rate"] == 0.0 and stats["flag"]


# --- integration on the fixture ---------------------------------------------------------

def test_compute_all_on_fixture():
    recs = ok_only(read_jsonl(FIXTURES / "generations_sample.jsonl"))
    out = compute_all(recs)
    assert set(out) == {"word_share", "openings", "titles", "self_similarity", "phrases", "cross_subject"}
    assert out["word_share"]["top"][0]["word"] == "light"  # planted
    assert out["titles"]["top"][0] == {"title": "the weight of light", "count": 2}  # planted


def _fixture_by_model():
    by_model: dict[str, list[dict]] = {}
    for r in ok_only(read_jsonl(FIXTURES / "generations_sample.jsonl")):
        by_model.setdefault(r["model"], []).append(r)
    return by_model


def test_self_similarity_on_fixture():
    by_model = _fixture_by_model()
    a = self_similarity_by_form(by_model["fixture-model-a"])
    b = self_similarity_by_form(by_model["fixture-model-b"])
    assert len(a) == 10 and len(b) >= 8      # every form with 2+ ok poems
    assert all(a[f] > b[f] for f in b)       # model A is the planted repetitive one


def test_same_subject_value_on_fixture():
    a = cross_subject_similarity(_fixture_by_model()["fixture-model-a"])
    assert a["same_subject_mean_jaccard"] is not None and a["n_pairs"] > 0
    assert a["same_subject_mean_jaccard"] >= a["mean_jaccard"]


def test_vocab_on_fixture():
    by_model = _fixture_by_model()
    overlap = top50_overlap(by_model)
    assert 0.0 < overlap["fixture-model-a"]["fixture-model-b"] < 1.0
    assert overlap["fixture-model-a"]["fixture-model-b"] == overlap["fixture-model-b"]["fixture-model-a"]
    a, b = by_model["fixture-model-a"], by_model["fixture-model-b"]
    assert {"light", "hush"} <= set(overrepresented(a, b))  # planted
