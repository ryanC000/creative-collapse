"""Task 2: output parsing and resumable runner (handoff doc: test_parse.py + resume test)."""

from collapse.common.io import append_jsonl, read_jsonl
from collapse.common.schemas import Generation
from collapse.generate.adapters import Completion
from collapse.generate.parse import classify, clean_body, split_title
from collapse.generate.runner import run_model
from collapse.generate.adapters import ChatClient
from types import SimpleNamespace
import json
import pytest

BODY = "line one of the poem\nline two of the poem"


def test_adapter_omits_unset_sampling_parameter():
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=BODY), finish_reason="stop")])

    client = object.__new__(ChatClient)
    client.model = "anthropic/claude-haiku-4.5"
    client._client = SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=create)))
    assert client.complete("poem", 1.0, None, 600).text == BODY
    assert calls[0]["temperature"] == 1.0
    assert "top_p" not in calls[0]
    client.complete("poem", 0.7, 0.8, 600)
    assert calls[1]["top_p"] == 0.8


def test_runner_records_omitted_sampling_as_null(tmp_path):
    out = tmp_path / "claude.jsonl"
    cfg = {"name": "claude", "temperature": 1.0, "top_p": None}
    run_model(cfg, [_prompt(1)], str(out), client=FakeClient())
    row = read_jsonl(out)[0]
    assert row["top_p"] is None
    assert Generation.from_dict(row).status == "ok"


# --- split_title ------------------------------------------------------------------------

def test_title_prefix():
    assert split_title(f"Title: The Weight of Rain\n\n{BODY}") == ("The Weight of Rain", BODY)


def test_title_in_bold():
    assert split_title(f"**The Weight of Rain**\n\n{BODY}") == ("The Weight of Rain", BODY)


def test_title_markdown_heading():
    assert split_title(f"# The Weight of Rain\n{BODY}") == ("The Weight of Rain", BODY)


def test_short_line_then_blank_is_title():
    assert split_title(f"\n\nShort Title\n\n{BODY}\n\n") == ("Short Title", BODY)


def test_no_title():
    assert split_title(BODY) == (None, BODY)


def test_short_first_line_without_blank_is_not_title():
    assert split_title(f"Short line\n{BODY}") == (None, f"Short line\n{BODY}")


# --- clean_body -------------------------------------------------------------------------

def test_chatter_removed():
    raw = f"Here is your poem:\n\n{BODY}\n\nLet me know if you'd like another!"
    assert clean_body(raw) == BODY


def test_sure_chatter_removed():
    assert clean_body(f"Sure! Here's a haiku about rain:\n{BODY}") == BODY


def test_code_fence_removed():
    assert clean_body(f"```\n{BODY}\n```") == BODY


def test_stanza_breaks_kept():
    poem = "a b c\nd e f\n\ng h i"
    assert clean_body(poem) == poem


# --- classify ---------------------------------------------------------------------------

def test_classify():
    assert classify(BODY, BODY, "stop") == "ok"
    assert classify("", "", "stop") == "empty"
    assert classify("Here is your poem:", "", "stop") == "empty"
    assert classify(BODY, BODY, "length") == "truncated"


# --- runner (resume) --------------------------------------------------------------------

class FakeClient:
    def __init__(self):
        self.prompts = []

    def complete(self, prompt, temperature, top_p, max_tokens, system=None):
        self.prompts.append(prompt)
        return Completion(text=f"Title: T\n\n{BODY}", finish_reason="stop")


def _prompt(i):
    return {"prompt_id": f"q{i}", "pair_id": f"p{i}", "form": "sonnet", "subject": "s",
            "rhyming": True, "generator_model": "g", "prompt_text": f"prompt {i}", "split": "public"}


def test_runner_resumes(tmp_path, make_gen):
    out = tmp_path / "fake.jsonl"
    append_jsonl(out, {**make_gen(BODY, model="fake"), "prompt_id": "q1", "pair_id": "p1"})
    client = FakeClient()
    cfg = {"name": "fake", "base_url": "http://x", "temperature": 0.7, "top_p": 0.9,
           "max_tokens": 600, "system_prompt": None}
    run_model(cfg, [_prompt(1), _prompt(2), _prompt(3)], str(out), client=client)

    rows = read_jsonl(out)
    assert client.prompts == ["prompt 2", "prompt 3"]
    assert sorted(r["prompt_id"] for r in rows) == ["q1", "q2", "q3"]
    for r in rows:
        Generation.from_dict(r)
    new = [r for r in rows if r["prompt_id"] != "q1"]
    assert all(r["title"] == "T" and r["poem"] == BODY and r["status"] == "ok" for r in new)
    assert all(r["model"] == "fake" and r["temperature"] == 0.7 and r["top_p"] == 0.9 for r in new)


def test_wrapping_quotes_removed():
    assert clean_body(f'"{BODY}"') == BODY


class SequenceClient:
    def __init__(self, results):
        self.results = iter(results)
        self.budgets = []

    def complete(self, prompt, temperature, top_p, max_tokens, system=None):
        self.budgets.append(max_tokens)
        result = next(self.results)
        if isinstance(result, Exception):
            raise result
        return result


def _cfg():
    return {"name": "fake", "temperature": 0.7, "top_p": 0.9, "max_tokens": 600}


def test_runner_retries_truncated_once(tmp_path):
    client = SequenceClient([Completion("partial", "length"), Completion(BODY, "stop")])
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1), _prompt(1)], str(out), client=client)
    assert client.budgets == [600, 1200]
    rows = read_jsonl(out)
    assert len(rows) == 1
    assert rows[0]["status"] == "ok"
    assert rows[0]["raw_output"] == BODY


def test_runner_keeps_final_empty_status(tmp_path):
    client = SequenceClient([Completion("", "stop"), Completion("", "stop")])
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1)], str(out), client=client)
    assert read_jsonl(out)[0]["status"] == "empty"


def test_runner_api_retries_and_continues(tmp_path, monkeypatch):
    import collapse.generate.runner as runner
    monkeypatch.setattr(runner, "wait_exponential", lambda **kwargs: lambda state: 0)
    client = SequenceClient([RuntimeError("offline")] * 3 + [Completion(BODY, "stop")])
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1), _prompt(2)], str(out), client=client)
    rows = read_jsonl(out)
    assert [row["status"] for row in rows] == ["error", "ok"]
    assert client.budgets == [600] * 4
    for row in rows:
        Generation.from_dict(row)


def test_runner_repairs_partial_last_row(tmp_path):
    import pytest
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1)], str(out), client=FakeClient())
    with out.open("a") as stream:
        stream.write('{"prompt_id":')
    with pytest.warns(UserWarning, match="partial last line"):
        run_model(_cfg(), [_prompt(1), _prompt(2)], str(out), client=FakeClient())
    assert [row["prompt_id"] for row in read_jsonl(out)] == ["q1", "q2"]


def test_run_logs_include_retry_usage_and_final_title_counts(tmp_path):
    client = SequenceClient([
        Completion("partial", "length", prompt_tokens=10, completion_tokens=600, total_tokens=610),
        Completion("Title: Rain\n\n" + BODY, "stop", prompt_tokens=10,
                   completion_tokens=20, total_tokens=30, provider="Example Provider"),
    ])
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1)], str(out), client=client)
    attempts = read_jsonl(tmp_path / ".runs/fake.attempts.jsonl")
    summary = json.loads((tmp_path / ".runs/fake.summary.json").read_text())
    assert [a["status"] for a in attempts] == ["truncated", "ok"]
    assert [a["max_tokens"] for a in attempts] == [600, 1200]
    assert attempts[1]["provider"] == "Example Provider"
    assert all(a["elapsed_seconds"] >= 0 for a in attempts)
    assert summary["reported_tokens"]["total_tokens"] == 640
    assert summary["attempts_without_usage"] == 0
    assert summary["missing_titles"] == 0
    assert summary["statuses"] == {"ok": 1}
    run_model(_cfg(), [_prompt(1)], str(out), client=client)
    assert len(read_jsonl(tmp_path / ".runs/fake.attempts.jsonl")) == 2


def test_resume_refuses_changed_sampling_or_prompt(tmp_path):
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1)], str(out), client=FakeClient())
    with pytest.raises(ValueError, match="settings or prompts changed"):
        run_model({**_cfg(), "temperature": 1.0}, [_prompt(1)], str(out), client=FakeClient())
    with pytest.raises(ValueError, match="settings or prompts changed"):
        run_model(_cfg(), [{**_prompt(1), "prompt_text": "different"}], str(out), client=FakeClient())


def test_model_output_lock_rejects_second_worker(tmp_path):
    out = tmp_path / "fake.jsonl"

    class NestedClient(FakeClient):
        def complete(self, *args, **kwargs):
            with pytest.raises(RuntimeError, match="Another worker owns"):
                run_model(_cfg(), [_prompt(1)], str(out), client=FakeClient())
            return super().complete(*args, **kwargs)

    run_model(_cfg(), [_prompt(1)], str(out), client=NestedClient())
    assert len(read_jsonl(out)) == 1


def test_resume_repairs_legacy_interrupted_attempt_without_regenerating(tmp_path):
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1)], str(out), client=FakeClient())
    before = out.read_bytes()
    attempts = tmp_path / ".runs/fake.attempts.jsonl"
    append_jsonl(attempts, {"prompt_id": "q2", "elapsed_seconds": 0.5})
    client = FakeClient()
    run_model(_cfg(), [_prompt(1)], str(out), client=client)
    assert client.prompts == []
    assert out.read_bytes() == before
    assert read_jsonl(attempts)[-1]["status"] == "interrupted"
    summary = json.loads((tmp_path / ".runs/fake.summary.json").read_text())
    assert summary["interrupted_attempts"] == 1
    assert summary["api_failures"] == 0


def test_keyboard_interrupt_logs_status_and_resume_generates_unsaved_prompt(tmp_path):
    class InterruptedClient:
        def complete(self, *args, **kwargs):
            raise KeyboardInterrupt

    out = tmp_path / "fake.jsonl"
    with pytest.raises(KeyboardInterrupt):
        run_model(_cfg(), [_prompt(1)], str(out), client=InterruptedClient())
    assert not out.exists()
    attempts = tmp_path / ".runs/fake.attempts.jsonl"
    assert read_jsonl(attempts)[0]["status"] == "interrupted"
    run_model(_cfg(), [_prompt(1)], str(out), client=FakeClient())
    assert read_jsonl(out)[0]["status"] == "ok"
    assert len(read_jsonl(attempts)) == 2


def test_concurrent_runner_writes_each_prompt_once(tmp_path):
    import threading
    import time

    class SlowClient:
        def __init__(self):
            self.prompts, self.active, self.peak = [], 0, 0
            self.lock = threading.Lock()

        def complete(self, prompt, temperature, top_p, max_tokens, system=None):
            with self.lock:
                self.prompts.append(prompt)
                self.active += 1
                self.peak = max(self.peak, self.active)
            time.sleep(0.02)
            with self.lock:
                self.active -= 1
            return Completion(f"T\n\n{BODY}", "stop", prompt_tokens=1, completion_tokens=2,
                              total_tokens=3)

    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1)], str(out), client=SlowClient())  # already saved: skipped
    client = SlowClient()
    prompts = [_prompt(i) for i in range(1, 41)] + [_prompt(5)]
    run_model(_cfg(), prompts, str(out), client=client, concurrency=8)
    rows = read_jsonl(out)
    assert sorted(r["prompt_id"] for r in rows) == sorted(f"q{i}" for i in range(1, 41))
    assert sorted(client.prompts) == sorted(f"prompt {i}" for i in range(2, 41))
    assert client.peak > 1
    assert all(r["status"] == "ok" and r["title"] == "T" for r in rows)
    attempts = read_jsonl(tmp_path / ".runs/fake.attempts.jsonl")
    assert len(attempts) == 40
    summary = json.loads((tmp_path / ".runs/fake.summary.json").read_text())
    assert summary["n_rows"] == 40 and summary["reported_tokens"]["total_tokens"] == 120


def test_concurrent_runner_stops_on_credit_error(tmp_path):
    class Err(Exception):
        status_code = 402

    class BrokeClient:
        def __init__(self):
            self.calls = 0

        def complete(self, *args, **kwargs):
            self.calls += 1
            raise Err()

    client = BrokeClient()
    with pytest.raises(RuntimeError, match="credits"):
        run_model(_cfg(), [_prompt(i) for i in range(50)], str(tmp_path / "f.jsonl"),
                  client=client, concurrency=4)
    assert client.calls < 50


def test_resume_retries_saved_api_error_rows(tmp_path, monkeypatch):
    import collapse.generate.runner as runner
    monkeypatch.setattr(runner, "wait_exponential", lambda **kwargs: lambda state: 0)
    out = tmp_path / "fake.jsonl"
    run_model(_cfg(), [_prompt(1), _prompt(2)], str(out),
              client=SequenceClient([RuntimeError("down")] * 3 + [Completion(BODY, "stop")]))
    assert [r["status"] for r in read_jsonl(out)] == ["error", "ok"]
    client = FakeClient()
    run_model(_cfg(), [_prompt(1), _prompt(2)], str(out), client=client)
    rows = read_jsonl(out)
    assert client.prompts == ["prompt 1"]
    assert sorted((r["prompt_id"], r["status"]) for r in rows) == [("q1", "ok"), ("q2", "ok")]


def test_rate_limits_get_more_attempts(tmp_path, monkeypatch):
    import collapse.generate.runner as runner
    monkeypatch.setattr(runner, "wait_exponential", lambda **kwargs: lambda state: 0)

    class RateLimited(Exception):
        status_code = 429

    client = SequenceClient([RateLimited()] * 5 + [Completion(BODY, "stop")])
    run_model(_cfg(), [_prompt(1)], str(tmp_path / "f.jsonl"), client=client)
    assert read_jsonl(tmp_path / "f.jsonl")[0]["status"] == "ok"
    assert len(client.budgets) == 6
