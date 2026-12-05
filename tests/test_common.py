"""Shared code (common/) and the fixture files' conformance to the data contracts."""

import pytest

from collapse.common.io import append_jsonl, read_jsonl, update_json, write_jsonl, read_json
from collapse.common.schemas import Generation, Prompt, ok_only
from collapse.common.text import STOPWORDS, body_lines, content_words, normalize, tokenize
from conftest import FIXTURES


# --- text -------------------------------------------------------------------------------

def test_normalize_matches_doc_example():
    assert normalize("In Twilight's Hush,") == "in twilight's hush"
    assert normalize("In Twilight’s Hush,") == "in twilight's hush"  # curly apostrophe


def test_normalize_punctuation_and_whitespace():
    assert normalize("Heart-break -- and\n\tthen  'tis done!") == "heart break and then tis done"
    assert normalize("lovers' ...") == "lovers"
    assert normalize("snake_case") == "snake case"


def test_tokenize_keeps_stopwords():
    assert tokenize("In the hush") == ["in", "the", "hush"]


def test_content_words_drops_stopwords_and_short_words():
    assert content_words("The ox and the light of time") == ["light", "time"]
    assert "light" not in STOPWORDS and "time" not in STOPWORDS


def test_body_lines_drops_blank_lines():
    assert body_lines("  one\n\n two \n\n\nthree\n") == ["one", "two", "three"]


# --- io ---------------------------------------------------------------------------------

def test_jsonl_roundtrip_and_append(tmp_path):
    p = tmp_path / "x.jsonl"
    write_jsonl(p, [{"a": 1}, {"a": "é"}])
    append_jsonl(p, {"a": 3})
    assert read_jsonl(p) == [{"a": 1}, {"a": "é"}, {"a": 3}]


def test_read_jsonl_skips_partial_last_line(tmp_path):
    p = tmp_path / "x.jsonl"
    p.write_text('{"a": 1}\n{"a": 2', encoding="utf-8")
    with pytest.warns(UserWarning):
        assert read_jsonl(p) == [{"a": 1}]


def test_read_jsonl_raises_on_corrupt_middle_line(tmp_path):
    p = tmp_path / "x.jsonl"
    p.write_text('{"a": 1}\n{"a": \n{"a": 3}\n', encoding="utf-8")
    with pytest.raises(ValueError):
        read_jsonl(p)


def test_update_json_merges_sections(tmp_path):
    p = tmp_path / "m.metrics.json"
    update_json(p, {"model": "m", "word_share": {"top": []}})
    update_json(p, {"rhyme": {"capability_pairs": 3}})
    assert set(read_json(p)) == {"model", "word_share", "rhyme"}


# --- schemas + fixtures -----------------------------------------------------------------

def test_schemas_reject_bad_rows():
    row = read_jsonl(FIXTURES / "generations_sample.jsonl")[0]
    with pytest.raises(ValueError):
        Generation.from_dict({**row, "status": "great"})
    with pytest.raises(ValueError):
        Generation.from_dict({**row, "surprise": 1})
    missing = dict(row)
    del missing["title"]
    with pytest.raises(ValueError):
        Generation.from_dict(missing)


def test_prompt_fixture_matches_format_1():
    rows = read_jsonl(FIXTURES / "prompts_sample.jsonl")
    assert rows
    for r in rows:
        Prompt.from_dict(r)
    assert len({r["prompt_id"] for r in rows}) == len(rows)


def test_generation_fixture_matches_format_2():
    rows = read_jsonl(FIXTURES / "generations_sample.jsonl")
    assert rows
    for r in rows:
        Generation.from_dict(r)
    assert 0 < len(ok_only(rows)) <= len(rows)
