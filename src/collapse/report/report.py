"""Build reports/report.md from data/scores/*.metrics.json. Owner: Task 4.

Every number in the report must trace to a score file. Report contents (handoff doc):
  1. Method summary crediting Matthews & Hamilton + scope note (measures collapse, not creativity)
  2. Profile table: one column per model + random baseline, with intervals
  3. Top-10 lists per model: words, openings, titles, rhyme pairs
  4. Figures: top-10 word shares; top-opening share vs baseline;
     rhyme capability vs concentration; self-similarity by form
  5. Findings and limitations (incl. the open questions in the Gaps section)
"""

from __future__ import annotations

SCOPE_NOTE = (
    "This adapts the study's measurement of collapse. "
    "It doesn't measure creativity."
)
CREDIT = (
    "Method adapted from Matthews & Hamilton, 'Language Models are Lazy Poets' "
    "(arXiv:2610.24223, 2026)."
)


def load_scores(scores_dir: str) -> dict[str, dict]:
    """{model_name: score_dict} for every *.metrics.json in scores_dir."""
    raise NotImplementedError("Task 4: load_scores")


def profile_table(scores: dict[str, dict]) -> str:
    """Markdown profile table (Step 5 template): measures x (models + random baseline)."""
    raise NotImplementedError("Task 4: profile_table")


def top10_lists(scores: dict[str, dict]) -> str:
    """Markdown top-10 lists per model: words, openings, titles, rhyme pairs."""
    raise NotImplementedError("Task 4: top10_lists")


def make_figures(scores: dict[str, dict], fig_dir: str) -> list[str]:
    """Write the four figures (matplotlib) to fig_dir; return their paths."""
    raise NotImplementedError("Task 4: make_figures")


def build_report(scores_dir: str, out_path: str, fig_dir: str) -> None:
    """Assemble report.md from the pieces above."""
    raise NotImplementedError("Task 4: build_report")
