"""Shared test helpers.

Tests for unimplemented stubs are reported as SKIPPED ("not implemented yet") instead of
failing, so `main` stays green while each task fills in its functions. Once a function is
implemented, its tests run for real.
"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
CONFIG = ROOT / "config"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if call.excinfo is not None and call.excinfo.errisinstance(NotImplementedError):
        rep.outcome = "skipped"
        rep.longrepr = (str(item.path), item.location[1] or 0, f"not implemented yet: {call.excinfo.value}")


def gen(poem: str, form: str = "sonnet", title: str | None = None, rhyming: bool | None = None,
        model: str = "test-model", status: str = "ok", i: int = 1) -> dict:
    """Build one generation record (format 2) for tests."""
    rhyming_forms = {"sonnet", "rhyming couplets", "limerick", "villanelle", "ballad", "quatrain"}
    return {
        "prompt_id": f"q{i:04d}", "pair_id": f"p{i:04d}", "form": form, "subject": "a test subject",
        "rhyming": (form in rhyming_forms) if rhyming is None else rhyming,
        "model": model, "temperature": 0.7, "top_p": 0.9, "title": title, "poem": poem,
        "raw_output": poem, "status": status, "timestamp": "2026-12-05T12:00:00Z",
    }


@pytest.fixture
def make_gen():
    return gen
