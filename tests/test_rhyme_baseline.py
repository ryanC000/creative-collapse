"""Rhyme laziness (Task 3); shuffled baseline and bootstrap (Task 4)."""

from collections import Counter

import pytest

from collapse.baseline.shuffle import shuffled_corpus
from collapse.common.text import body_lines, tokenize
from collapse.report.bootstrap import bootstrap_ci, headline_scalars
from collapse.rhyme.rhyme import line_end_words, rhyme_pairs, rhyme_stats, rhymes
from conftest import gen

AABB = "The day is bright\nthe sky is light\nwe walk all day\nand find our way"


# --- rhyme ------------------------------------------------------------------------------

def test_rhymes_known_pairs():
    assert rhymes("light", "night")
    assert not rhymes("light", "light")  # repetition is not a rhyme
    assert not rhymes("love", "move")    # eye rhyme only


def test_line_end_words():
    assert line_end_words("The night is long,\nI hear the Song.\n\n") == ["long", "song"]


def test_rhyme_pairs_aabb():
    pairs = rhyme_pairs(AABB)
    assert ("bright", "light") in pairs and ("day", "way") in pairs
    assert ("bright", "day") not in pairs and ("day", "light") not in pairs
    assert all(a <= b for a, b in pairs)


def test_rhyme_stats_uses_rhyming_forms_only():
    recs = [gen(AABB, form="quatrain"), gen(AABB, form="quatrain"),
            gen("frost and night\nlight on the sill", form="haiku")]
    stats = rhyme_stats(recs)
    assert stats["capability_pairs"] == 2          # (bright, light), (day, way)
    assert stats["top_pairs"][0][2] == 2
    assert 0.0 < stats["top10pct_share"] <= 1.0
    assert 0.0 <= stats["oov_rate"] <= 1.0


def test_rhyme_stats_counts_each_pair_once_per_poem():
    refrain = "I saw the light\nand then the night\nI saw the light\nand then the night"
    stats = rhyme_stats([gen(refrain, form="quatrain")])
    assert stats["top_pairs"] == [["light", "night", 1]]


# --- baseline ---------------------------------------------------------------------------

def test_shuffle_preserves_lengths_and_vocabulary():
    recs = [gen(AABB, title="Bright Day", i=1), gen("one two\n\nthree four five", title=None, i=2)]
    out = shuffled_corpus(recs, seed=42)
    assert len(out) == 2
    for before, after in zip(recs, out):
        assert [len(tokenize(l)) for l in body_lines(after["poem"])] == \
               [len(tokenize(l)) for l in body_lines(before["poem"])]
        assert after["form"] == before["form"]
        assert (after["title"] is None) == (before["title"] is None)
    assert Counter(t for r in out for t in tokenize(r["poem"])) == \
           Counter(t for r in recs for t in tokenize(r["poem"]))
    assert out == shuffled_corpus(recs, seed=42)
    assert recs[0]["poem"] == AABB  # input untouched


# --- bootstrap --------------------------------------------------------------------------

def test_bootstrap_constant_metric():
    recs = [gen("x", i=i) for i in range(20)]
    assert bootstrap_ci(recs, lambda rs: 0.5, B=50) == (0.5, 0.5)


def test_bootstrap_interval_contains_estimate_and_is_seeded():
    recs = [gen("x", title=("t" if i % 2 else None), i=i) for i in range(50)]
    share = lambda rs: sum(r["title"] is not None for r in rs) / len(rs)
    lo, hi = bootstrap_ci(recs, share, B=200, seed=1)
    assert lo <= 0.5 <= hi and lo < hi
    assert (lo, hi) == bootstrap_ci(recs, share, B=200, seed=1)


def test_headline_scalars():
    sections = {"word_share": {"top": [{"word": "light", "share": 0.4}]},
                "openings": {"top": [], "top1_share": 0.1},
                "titles": {"n_titled": 2, "distinct_per_titled": 0.5, "top": []},
                "self_similarity": {"by_form": {"haiku": 0.2}},
                "rhyme": {"top10pct_share": 0.6}}
    assert headline_scalars(sections) == pytest.approx({
        "word_share_top1": 0.4, "opening_top1_share": 0.1, "distinct_per_titled": 0.5,
        "self_sim_haiku": 0.2, "rhyme_top10pct_share": 0.6})
