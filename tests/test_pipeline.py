"""Task 1: the prompt pipeline finishes in one command, resumes after a crash, and only
freezes a complete, valid, balanced prompt set."""

from __future__ import annotations

import importlib.util
import re
import sys
import threading

import pytest

from collapse.common.io import read_json, read_jsonl, write_jsonl
from collapse.generate.adapters import Completion
from collapse.prompts import pipeline as pl
from conftest import ROOT

FORMS = [{"name": "sonnet", "rhyming": True, "aliases": ["sonnets"]},
         {"name": "haiku", "rhyming": False, "aliases": []},
         {"name": "rhyming couplets", "rhyming": True, "aliases": ["couplets"]}]
SUBJECTS = [f"a {w} kettle" for w in ("red", "blue", "green", "black", "white",
                                      "tall", "small", "old", "new", "odd")]
GENS = [{"name": "gen-a"}, {"name": "gen-b"}, {"name": "gen-c"}]
ALIASES = {f["name"]: tuple(f["aliases"]) for f in FORMS}
_PAIR_RE = re.compile(r"The poem must be a (.+?) about (.+?)\.\n")


class FakeClient:
    """Answers the meta-prompt with a valid, unique request; `script` overrides replies."""

    def __init__(self, name="gen", script=None, fail_on=None):
        self.name, self.script, self.fail_on = name, list(script or []), fail_on
        self.calls, self._n, self._lock = [], 0, threading.Lock()

    def complete(self, prompt, temperature, top_p, max_tokens, system=None):
        if prompt == "Reply with OK.":  # preflight ping
            if self.fail_on == "*":
                raise ConnectionError("server down")
            return Completion("OK", "stop")
        form, subject = _PAIR_RE.search(prompt).groups()
        with self._lock:
            self.calls.append((form, subject))
            self._n += 1
            n = self._n
        if self.fail_on and self.fail_on in subject:
            raise ConnectionError("server down")
        if self.script:
            return Completion(self.script.pop(0), "stop")
        return Completion(f"Please write me a {form} about {subject}, take {self.name}-{n}.", "stop")


def grid():
    from collapse.prompts.grid import build_grid, split_subjects
    public, heldout = split_subjects(SUBJECTS)
    split_of = {s: "public" for s in public} | {s: "heldout" for s in heldout}
    return build_grid(FORMS, SUBJECTS), split_of


PAIR = {"pair_id": "p0001", "form": "sonnet", "subject": "a red kettle", "rhyming": True}


def run_one(client, accepted=None, max_attempts=3):
    return pl.generate_valid(PAIR, {"name": "g"}, client, ALIASES["sonnet"],
                             set() if accepted is None else accepted, threading.Lock(),
                             max_attempts=max_attempts, api_wait_max=0)


# --- generate_valid ----------------------------------------------------------------------

def test_invalid_reply_is_regenerated():
    client = FakeClient(script=["A poem please.", "Could you write a sonnet about my red kettle?"])
    rec = run_one(client)
    assert rec["status"] == "ok" and rec["attempts"] == 2
    assert rec["prompt_text"] == "Could you write a sonnet about my red kettle?"
    assert [r["reason"] for r in rec["rejected"]] == ["too_short"]


def test_duplicate_counts_as_rejected_attempt():
    text = "Could you write a sonnet about my red kettle?"
    accepted = {pl.dedupe_key(text.upper())}
    rec = run_one(FakeClient(script=[text, text + " Thanks!"]), accepted)
    assert rec["status"] == "ok" and [r["reason"] for r in rec["rejected"]] == ["duplicate"]
    assert pl.dedupe_key(text + " Thanks!") in accepted


def test_pair_fails_after_max_attempts():
    rec = run_one(FakeClient(script=["Write a haiku about a red kettle, please, now."] * 3))
    assert rec["status"] == "failed" and rec["prompt_text"] is None
    assert [r["reason"] for r in rec["rejected"]] == ["no_form"] * 3


def test_api_errors_are_retried():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionError("blip")
        return "ok"

    assert pl.call_with_retries(flaky, attempts=5, wait_max=0) == "ok" and len(calls) == 3
    with pytest.raises(ConnectionError):
        pl.call_with_retries(lambda: (_ for _ in ()).throw(ConnectionError("down")),
                             attempts=2, wait_max=0)


# --- planning, resume, assembly ----------------------------------------------------------

def test_plan_skips_done_and_overridden_pairs_and_keeps_assignment():
    pairs, _ = grid()
    full = pl.plan_jobs(pairs, GENS, {}, {})
    assert len(full) == 30
    progress = {"p0001": {"status": "ok"}, "p0002": {"status": "failed"}}
    jobs = pl.plan_jobs(pairs, GENS, progress, {"p0003": "x"})
    assert [p["pair_id"] for p, _ in jobs][:2] == ["p0002", "p0004"]
    assert dict((p["pair_id"], g["name"]) for p, g in jobs) == \
        {p["pair_id"]: g["name"] for p, g in full if p["pair_id"] not in ("p0001", "p0003")}
    assert len(pl.plan_jobs(pairs, GENS, {}, {}, limit=5)) == 5


def test_load_progress_keeps_latest_and_drops_stale(tmp_path):
    pairs, _ = grid()
    p = tmp_path / "progress.jsonl"
    base = {"pair_id": "p0001", "form": "sonnet", "subject": SUBJECTS[0]}
    write_jsonl(p, [{**base, "status": "failed"}, {**base, "status": "ok"},
                    {"pair_id": "p0002", "form": "sonnet", "subject": "something else",
                     "status": "ok"}])
    progress = pl.load_progress(p, pairs)
    assert progress["p0001"]["status"] == "ok" and "p0002" not in progress


def test_run_pending_checkpoints_and_aborts_on_outage(tmp_path, monkeypatch):
    monkeypatch.setattr(pl, "call_with_retries", lambda fn, *a, **k: fn())
    pairs, _ = grid()
    jobs = pl.plan_jobs(pairs, GENS, {}, {})
    clients = {g["name"]: FakeClient(g["name"], fail_on="old") for g in GENS}
    path = tmp_path / "progress.jsonl"
    with pytest.raises(ConnectionError):
        pl.run_pending(jobs, clients, ALIASES, set(), path, workers=1)
    done = read_jsonl(path)
    assert done and all(r["status"] == "ok" for r in done)
    assert len(done) < 30 and "old" not in " ".join(r["subject"] for r in done)


def test_assemble_prefers_override_and_reports_missing():
    pairs, split_of = grid()
    progress = {"p0001": {"status": "ok", "prompt_text": "generated", "generator_model": "gen-a"},
                "p0002": {"status": "ok", "prompt_text": "generated 2", "generator_model": "gen-b"}}
    prompts, missing = pl.assemble(pairs[:3], split_of, progress, {"p0002": "fixed by hand"})
    assert [(p["prompt_id"], p["generator_model"], p["prompt_text"]) for p in prompts] == [
        ("q0001", "gen-a", "generated"), ("q0002", pl.HAND_FIXED, "fixed by hand")]
    assert [m["pair_id"] for m in missing] == ["p0003"]


# --- checks ------------------------------------------------------------------------------

def complete_set():
    pairs, split_of = grid()
    progress = {}
    for i, (pair, gen) in enumerate(pl.plan_jobs(pairs, GENS, {}, {})):
        progress[pair["pair_id"]] = {
            "status": "ok", "generator_model": gen["name"], "attempts": 1, "rejected": [],
            "prompt_text": f"Please write me a {pair['form']} about {pair['subject']}, no. {i}."}
    prompts, missing = pl.assemble(pairs, split_of, progress, {})
    assert not missing
    return prompts, pairs, split_of, progress


def check(prompts, pairs, split_of, overrides=None):
    return pl.check_prompt_set(prompts, pairs, split_of, ALIASES, [g["name"] for g in GENS],
                               overrides)


def test_complete_set_passes_checks():
    prompts, pairs, split_of, _ = complete_set()
    assert check(prompts, pairs, split_of) == []


def test_checks_catch_missing_invalid_duplicate_and_unknown_override():
    prompts, pairs, split_of, _ = complete_set()
    prompts[1] = {**prompts[1], "prompt_text": prompts[0]["prompt_text"].upper()}
    prompts[2] = {**prompts[2], "prompt_text": "Write a limerick about a red kettle, please now."}
    problems = check(prompts[:-1], pairs, split_of, {"p9999": "x"})
    text = "\n".join(problems)
    for needle in ("unknown pair p9999", "29 prompts for 30 pairs", "split counts",
                   "invalid: no_form", "duplicated up to case"):
        assert needle in text, needle


def test_checks_catch_generator_imbalance():
    prompts, pairs, split_of, _ = complete_set()
    prompts = [{**p, "generator_model": "gen-a"} if i < 5 else p for i, p in enumerate(prompts)]
    assert any("generator" in p for p in check(prompts, pairs, split_of))


def test_overlap_with_models_under_test():
    gens = [{"name": "qwen-small", "model_id": "Qwen/Qwen2.5-7B-Instruct"}, {"name": "other"}]
    models = [{"name": "qwen2.5-7b", "model_id": "qwen/qwen2.5-7b-instruct"}]
    assert pl.overlap_with_models_under_test(gens, models) == ["qwen-small"]
    assert pl.overlap_with_models_under_test(gens, []) == []


def test_summary_examples_are_public_only():
    prompts, _, _, progress = complete_set()
    summary = pl.summarize(prompts, progress, GENS, seed=42, overlap=[], n_examples=50)
    public_ids = {p["prompt_id"] for p in prompts if p["split"] == "public"}
    assert {e["prompt_id"] for e in summary["examples"]} == public_ids
    assert summary["n_prompts"] == 30 and summary["attempts"] == {1: 30}


def test_frozen_set_is_not_overwritten(tmp_path):
    pl.check_not_frozen(tmp_path)
    (tmp_path / "prompts_public.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(pl.FrozenError):
        pl.check_not_frozen(tmp_path)
    pl.check_not_frozen(tmp_path, force=True)


# --- the script, end to end --------------------------------------------------------------

def load_script():
    spec = importlib.util.spec_from_file_location("make_prompts", ROOT / "scripts" / "make_prompts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_config(cfg):
    cfg.mkdir()
    forms = "forms:\n" + "".join(
        f"  - name: {f['name']}\n    rhyming: {str(f['rhyming']).lower()}\n    aliases: {f['aliases']}\n"
        for f in FORMS)
    (cfg / "forms.yaml").write_text(forms, encoding="utf-8")
    (cfg / "subjects.yaml").write_text(
        "subjects:\n" + "".join(f"  - {s}\n" for s in SUBJECTS), encoding="utf-8")
    (cfg / "generators.yaml").write_text(
        "temperature: 1.0\ngenerators:\n" + "".join(
            f"  - name: {g['name']}\n    base_url: http://localhost:1/v1\n" for g in GENS),
        encoding="utf-8")


def test_script_resumes_after_outage_then_freezes_once(tmp_path, monkeypatch, capsys):
    script = load_script()
    monkeypatch.setattr(pl, "call_with_retries", lambda fn, *a, **k: fn())
    cfg, out = tmp_path / "config", tmp_path / "prompts"
    write_config(cfg)
    clients = {}

    def make_client(g, fail_on=None):
        clients[g["name"]] = FakeClient(g["name"], fail_on=fail_on)
        return clients[g["name"]]

    def run(*extra):
        monkeypatch.setattr(sys, "argv", ["make_prompts.py", "--config", str(cfg),
                                          "--out", str(out), "--workers", "1", *extra])
        return script.main()

    # 1) the server dies partway through: exit 1, finished pairs checkpointed, nothing frozen
    monkeypatch.setattr(script.ChatClient, "from_config", lambda g: make_client(g, "old"))
    assert run() == 1
    first = len(read_jsonl(out / pl.PROGRESS_FILE))
    assert 0 < first < 30 and not (out / "prompts_public.jsonl").exists()

    # 2) rerun: only the remaining pairs are generated, then the set freezes
    monkeypatch.setattr(script.ChatClient, "from_config", make_client)
    assert run() == 0
    assert sum(len(c.calls) for c in clients.values()) == 30 - first
    public = read_jsonl(out / "prompts_public.jsonl")
    heldout = read_jsonl(out / "prompts_heldout.jsonl")
    assert len(public) == 24 and len(heldout) == 6
    assert read_json(out / pl.SUMMARY_FILE)["n_prompts"] == 30

    # 3) a third run refuses to touch the frozen set
    assert run() == 1
    assert "already holds a frozen prompt set" in capsys.readouterr().err


def test_script_trial_run_freezes_nothing(tmp_path, monkeypatch):
    script = load_script()
    cfg, out = tmp_path / "config", tmp_path / "prompts"
    write_config(cfg)
    monkeypatch.setattr(script.ChatClient, "from_config", lambda g: FakeClient(g["name"]))
    monkeypatch.setattr(sys, "argv", ["make_prompts.py", "--config", str(cfg), "--out", str(out),
                                      "--limit", "4"])
    assert script.main() == 0
    assert len(read_jsonl(out / pl.PROGRESS_FILE)) == 4
    assert not (out / "prompts_public.jsonl").exists()


def test_preflight_names_unreachable_generators():
    gens = [{"name": "up", "base_url": "http://a"}, {"name": "down", "base_url": "http://b"}]
    clients = {"up": FakeClient("up"), "down": FakeClient("down", fail_on="*")}
    errors = pl.preflight(gens, clients)
    assert len(errors) == 1 and errors[0].startswith("down (http://b): ConnectionError")
    assert clients["up"].calls == []  # pings are not counted as generation calls


def test_script_stops_early_when_a_generator_is_down(tmp_path, monkeypatch, capsys):
    script = load_script()
    cfg, out = tmp_path / "config", tmp_path / "prompts"
    write_config(cfg)
    monkeypatch.setattr(script.ChatClient, "from_config",
                        lambda g: FakeClient(g["name"], fail_on="*" if g["name"] == "gen-b" else None))
    monkeypatch.setattr(sys, "argv", ["make_prompts.py", "--config", str(cfg), "--out", str(out)])
    assert script.main() == 1
    assert "gen-b" in capsys.readouterr().err
    assert not (out / pl.PROGRESS_FILE).exists()


def test_generators_config_has_one_generator():
    from conftest import CONFIG
    script = load_script()
    gens = script.load_generators(CONFIG)
    assert len(gens) == 1
    assert {"temperature", "top_p", "max_tokens"} <= set(gens[0])  # top-level defaults merged


def test_single_generator_writes_every_prompt(tmp_path, monkeypatch):
    script = load_script()
    cfg, out = tmp_path / "config", tmp_path / "prompts"
    write_config(cfg)
    (cfg / "generators.yaml").write_text(
        "generators:\n  - name: solo\n    base_url: http://localhost:1/v1\n", encoding="utf-8")
    monkeypatch.setattr(script.ChatClient, "from_config", lambda g: FakeClient(g["name"]))
    monkeypatch.setattr(sys, "argv", ["make_prompts.py", "--config", str(cfg), "--out", str(out)])
    assert script.main() == 0
    rows = read_jsonl(out / "prompts_public.jsonl") + read_jsonl(out / "prompts_heldout.jsonl")
    assert len(rows) == 30 and {r["generator_model"] for r in rows} == {"solo"}


def load_import_script():
    spec = importlib.util.spec_from_file_location("import_prompts", ROOT / "scripts" / "import_prompts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_imported_prompts_are_validated_then_frozen(tmp_path, monkeypatch, capsys):
    cfg, out = tmp_path / "config", tmp_path / "prompts"
    write_config(cfg)
    (cfg / "generators.yaml").write_text(
        "generators:\n  - name: agents\n    base_url: http://unused/v1\n", encoding="utf-8")
    pairs, _ = grid()
    rows = [{"pair_id": p["pair_id"],
             "prompt_text": f'"Could you write a {p["form"]} about {p["subject"]}s, take {i}?"'}
            for i, p in enumerate(pairs)]
    rows[0]["prompt_text"] = "Write a poem about kettles please."       # no form
    rows[2]["prompt_text"] = rows[1]["prompt_text"]                     # duplicate of p0002
    batch = tmp_path / "batch.jsonl"
    write_jsonl(batch, rows + [{"pair_id": "p9999", "prompt_text": "x"}])

    imp = load_import_script()
    monkeypatch.setattr(sys, "argv", ["import_prompts.py", "--config", str(cfg), "--out", str(out),
                                      "--generator", "agents", str(batch)])
    assert imp.main() == 1                       # the unknown pair_id is reported
    text = capsys.readouterr().out
    assert "imported 28 prompts" in text and "'no_form': 1" in text and "'duplicate': 1" in text

    # fix the two invalid pairs, re-import: accepted pairs are skipped, not replaced
    fixed = [{"pair_id": "p0001", "prompt_text": "Write a sonnet about a red kettle."},
             {"pair_id": "p0003", "prompt_text": "Sonnet about a green kettle, please."},
             rows[5]]
    write_jsonl(batch, fixed)
    assert imp.main() == 0
    assert "imported 2 prompts; skipped 1" in capsys.readouterr().out

    script = load_script()
    monkeypatch.setattr(script.ChatClient, "from_config",
                        lambda g: pytest.fail("no generator calls when every pair is imported"))
    monkeypatch.setattr(sys, "argv", ["make_prompts.py", "--config", str(cfg), "--out", str(out)])
    assert script.main() == 0
    rows = read_jsonl(out / "prompts_public.jsonl") + read_jsonl(out / "prompts_heldout.jsonl")
    assert len(rows) == 30 and {r["generator_model"] for r in rows} == {"agents"}
    assert not any(r["prompt_text"].startswith('"') for r in rows)   # cleaned
