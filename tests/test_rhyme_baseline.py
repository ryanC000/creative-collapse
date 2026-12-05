"""Rhyme laziness (Task 3); shuffled baseline and bootstrap (Task 4)."""

from collections import Counter

import pytest

from collapse.baseline.shuffle import shuffled_corpus
from collapse.common.text import body_lines, tokenize
from collapse.report.bootstrap import bootstrap_ci, bootstrap_cis, headline_scalars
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


def test_shuffle_keeps_stanza_breaks_and_wordless_lines():
    recs = [gen("one two\n\nthree\n—\nfour five six", title="—", i=1)]
    out = shuffled_corpus(recs, seed=3)[0]
    assert [len(tokenize(l)) for l in out["poem"].splitlines()] == [2, 0, 1, 0, 3]
    assert out["poem"].splitlines()[1] == "" and out["poem"].splitlines()[3] == "—"
    assert out["title"] == "—"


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


def test_bootstrap_cis_one_pass_for_all_scalars():
    recs = [gen("x", title=("t" if i % 2 else None), i=i) for i in range(50)]
    calls = []

    def scalars(rs):
        calls.append(1)
        share = sum(r["title"] is not None for r in rs) / len(rs)
        return {"share": share, "const": 0.25, "missing": float("nan")}

    cis = bootstrap_cis(recs, scalars, B=100, seed=1)
    assert len(calls) == 101  # once on the sample (the estimate), once per resample
    assert set(cis) == {"share", "const"}
    assert cis["const"] == (0.25, 0.25)
    assert cis["share"] == bootstrap_ci(recs, lambda rs: scalars(rs)["share"], B=100, seed=1)


def test_bootstrap_copies_are_not_repeats():
    """README Teammate 3: on 1,000 poems with no repeated opening, a resample's copies of a
    poem must not count as repeats (naively ~0.63). Needs Task 3's opening_stats to count
    repeats only across different prompt_ids; skipped until opening_stats is implemented."""
    from collapse.metrics.openings import opening_stats
    recs = [gen(f"alpha{i} beta{i} gamma{i} delta", i=i) for i in range(1000)]
    assert opening_stats(recs)["repeated_share"] == 0.0
    assert bootstrap_ci(recs, lambda rs: opening_stats(rs)["repeated_share"], B=20) == (0.0, 0.0)


def test_bootstrap_same_result_for_any_workers():
    recs = [gen("x", title=("t" if i % 3 else None), i=i) for i in range(60)]
    share = lambda rs: {"share": sum(r["title"] is not None for r in rs) / len(rs)}
    assert bootstrap_cis(recs, share, B=40, seed=2, workers=1) == \
        bootstrap_cis(recs, share, B=40, seed=2, workers=3)


def test_bootstrap_interval_contains_estimate_for_repeat_measures():
    """Copies in a resample aren't repeats, so repeated_share is lower in every resample than
    in the sample; the interval is centred on the estimate, so it still contains it."""
    from collapse.metrics.openings import opening_stats
    # poems 0-99 come in pairs with the same opening; a resample that misses one poem of a
    # pair loses the other's repeat, so the plain percentile interval sits below 0.5
    recs = [gen(f"pair{i // 2} start here tail" if i < 100 else f"alpha{i} beta{i} gamma{i}", i=i)
            for i in range(200)]
    est = opening_stats(recs)["repeated_share"]
    assert est == 0.5
    lo, hi = bootstrap_ci(recs, lambda rs: opening_stats(rs)["repeated_share"], B=100, seed=1)
    assert lo <= est <= hi


def test_bootstrap_interval_clipped_to_bounds():
    recs = [gen("x", title=("t" if i == 0 else None), i=i) for i in range(50)]
    share = lambda rs: sum(r["title"] is not None for r in rs) / len(rs)
    lo, _ = bootstrap_ci(recs, share, B=200, seed=1)
    assert lo >= 0.0


def test_headline_scalars_newer_sections():
    sections = {"openings": {"top": [], "top1_share": 0.1, "repeated_share": 0.3},
                "phrases": {"n": 4, "top": [{"phrase": "in the hush of", "share": 0.05}],
                            "top_mean_share": 0.03},
                "cross_subject": {"mean_jaccard": 0.08, "same_subject_mean_jaccard": 0.11},
                "titles": {"n_titled": 0, "distinct_per_titled": 0.0, "top": []}}
    assert headline_scalars(sections) == pytest.approx({
        "opening_top1_share": 0.1, "opening_repeated_share": 0.3, "phrase_top1_share": 0.05,
        "cross_subject_jaccard": 0.08, "same_subject_jaccard": 0.11, "distinct_per_titled": 0.0})
    # Fields not there yet are left out rather than failing.
    assert headline_scalars({"cross_subject": {"mean_jaccard": 0.08, "same_subject_mean_jaccard": None},
                             "phrases": {"n": 4, "top": [], "top_mean_share": 0.0}}) ==         {"cross_subject_jaccard": 0.08, "phrase_top1_share": 0.0}


def test_headline_scalars():
    sections = {"word_share": {"top": [{"word": "light", "share": 0.4}]},
                "openings": {"top": [], "top1_share": 0.1},
                "titles": {"n_titled": 2, "distinct_per_titled": 0.5, "top": []},
                "self_similarity": {"by_form": {"haiku": 0.2}},
                "rhyme": {"top10pct_share": 0.6}}
    assert headline_scalars(sections) == pytest.approx({
        "word_share_top1": 0.4, "opening_top1_share": 0.1, "distinct_per_titled": 0.5,
        "self_sim_haiku": 0.2, "rhyme_top10pct_share": 0.6})
