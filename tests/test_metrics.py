"""Task 3: measures 1-5, each with a known answer."""

import pytest

from collapse.common.io import read_jsonl
from collapse.common.schemas import ok_only
from collapse.metrics import compute_all
from collapse.metrics.openings import opening, opening_stats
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
    recs = [gen("In the hush of rain"), gen("In the hush, a bell"), gen("in the HUSH we wait"),
            gen("Morning breaks open")]
    stats = opening_stats(recs)
    assert stats["top1_share"] == 0.75
    assert stats["top"][0] == {"opening": "in the hush", "share": 0.75}


# --- 3. titles --------------------------------------------------------------------------

def test_title_stats():
    recs = [gen("x", title="The Weight of Light"), gen("x", title="the weight of light!"),
            gen("x", title="Rain"), gen("x", title=None)]
    stats = title_stats(recs)
    assert stats["n_titled"] == 3
    assert stats["distinct_per_titled"] == pytest.approx(2 / 3)
    assert stats["top"][0] == {"title": "the weight of light", "count": 2}


# --- 4. self-similarity -----------------------------------------------------------------

def test_jaccard():
    assert jaccard({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)
    assert jaccard(set(), set()) == 0.0


def test_self_similarity_by_form():
    recs = [gen("frost on the window", form="haiku"), gen("frost on the window", form="haiku"),
            gen("river stones gather", form="sonnet"), gen("copper kettle hums", form="sonnet"),
            gen("lonely ode poem", form="ode")]
    sims = self_similarity_by_form(recs)
    assert sims["haiku"] == pytest.approx(1.0)
    assert sims["sonnet"] == pytest.approx(0.0)
    assert "ode" not in sims  # fewer than 2 poems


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


# --- integration on the fixture ---------------------------------------------------------

def test_compute_all_on_fixture():
    recs = ok_only(read_jsonl(FIXTURES / "generations_sample.jsonl"))
    out = compute_all(recs)
    assert set(out) == {"word_share", "openings", "titles", "self_similarity"}
    assert out["word_share"]["top"][0]["word"] == "light"  # planted
    assert out["titles"]["top"][0] == {"title": "the weight of light", "count": 2}  # planted
