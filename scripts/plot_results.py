"""Render the final benchmark CSV and score profiles as four README figures.

    python scripts/plot_results.py
    python scripts/plot_results.py --input reports/final_scores.csv --out reports/figures
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter


MODEL_LABELS = {
    "gemini-2.5-flash-lite-openrouter": "Gemini 2.5 Flash-Lite",
    "qwen2.5-3b-instruct": "Qwen2.5 3B Instruct",
    "gpt-4.1-mini-2025-04-14": "GPT-4.1 mini",
    "llama-3.1-8b-instruct-openrouter": "Llama 3.1 8B Instruct",
    "llama-3.1-70b-instruct-openrouter": "Llama 3.1 70B Instruct",
    "qwen2.5-72b-instruct-openrouter": "Qwen2.5 72B Instruct",
}
COMPONENTS = (
    ("opening", "Repeated openings", "#285878"),
    ("rhyme", "Rhyme concentration", "#168B87"),
    ("phrase", "Recurring phrases", "#D79736"),
)
NUMERIC_FIELDS = (
    "cci", "form_adherence", "subject_adherence", "top_word_share",
    *(f"{key}_cci_contribution" for key, _, _ in COMPONENTS),
)
FORMS = (
    "sonnet", "haiku", "rhyming couplets", "limerick", "villanelle",
    "ballad", "ode", "tanka", "free verse", "quatrain",
)


def load_results(path: Path) -> list[dict]:
    """Read required values at full precision; use the same CCI order in every chart."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"model", "top_word", *NUMERIC_FIELDS}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")
        rows = list(reader)
    if not rows:
        raise ValueError("The results CSV has no model rows")
    if len({row["model"] for row in rows}) != len(rows):
        raise ValueError("Model names must be unique")
    for row in rows:
        for key in NUMERIC_FIELDS:
            row[key] = float(row[key])
            if not math.isfinite(row[key]) or row[key] < 0:
                raise ValueError(f"Invalid {key} for {row['model']}")
        for key in ("form_adherence", "subject_adherence", "top_word_share"):
            if row[key] > 1:
                raise ValueError(f"{key} must be a fraction between 0 and 1")
        total = sum(row[f"{key}_cci_contribution"] for key, _, _ in COMPONENTS)
        if row["cci"] > 100 or not math.isclose(total, row["cci"], abs_tol=1e-6):
            raise ValueError(f"CCI contributions do not match a valid total for {row['model']}")
    return sorted(rows, key=lambda row: (row["cci"], row["model"]))


def load_form_rates(rows: list[dict], scores: Path) -> list[list[float]]:
    """Match profiles to CSV models and preserve their shared row order."""
    matrix = []
    for row in rows:
        path = scores / f"{row['model']}.metrics.json"
        profile = json.loads(path.read_text(encoding="utf-8"))
        if profile.get("model") != row["model"]:
            raise ValueError(f"Profile model does not match CSV model: {path}")
        rates = profile.get("adherence", {}).get("form_by_form", {})
        values = []
        for form in FORMS:
            value = rates.get(form)
            if (not isinstance(value, (int, float)) or not math.isfinite(value)
                    or not 0 <= value <= 1):
                raise ValueError(f"Missing or invalid {form} adherence in {path}")
            values.append(float(value))
        matrix.append(values)
    return matrix


def plot_form_adherence(rows: list[dict], matrix: list[list[float]], out: Path, source: str) -> None:
    fig, ax = plt.subplots(figsize=(13.5, max(6.8, 3.2 + 0.6 * len(rows))))
    fig.subplots_adjust(left=0.26, right=0.96, top=0.75, bottom=0.25)
    fig.text(0.04, 0.94, "Form adherence by poetic form", fontsize=20, weight="bold", color="#17364B")
    fig.text(0.04, 0.88, "Share passing structural checks within each form. Darker cells indicate higher adherence.",
             fontsize=11, color="#526574")
    fig.text(0.04, 0.83, "Models follow ascending CCI order. Checks do not assess full poetic correctness.",
             fontsize=10, color="#526574")
    palette = LinearSegmentedColormap.from_list("adherence", ["#F1F6F8", "#168B87", "#17364B"])
    heatmap = ax.imshow(matrix, vmin=0, vmax=1, cmap=palette, aspect="auto", interpolation="nearest")
    ax.set_xticks(range(len(FORMS)), [form.capitalize().replace(" ", "\n") for form in FORMS], fontsize=9)
    ax.set_yticks(range(len(rows)), [MODEL_LABELS.get(r["model"], r["model"]) for r in rows])
    ax.tick_params(axis="both", length=0, pad=12)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for y, values in enumerate(matrix):
        for x, value in enumerate(values):
            ax.text(x, y, f"{100 * value:.0f}%", ha="center", va="center", fontsize=10,
                    color="white" if value >= 0.5 else "#17364B", weight="bold")
    colorbar_ax = fig.add_axes((0.66, 0.10, 0.30, 0.02))
    colorbar = fig.colorbar(heatmap, cax=colorbar_ax, orientation="horizontal", ticks=[0, 0.5, 1])
    colorbar.ax.xaxis.set_major_formatter(PercentFormatter(1))
    colorbar.ax.tick_params(length=0, labelsize=9)
    colorbar.outline.set_visible(False)
    fig.text(0.04, 0.045, f"Source: {source}", fontsize=9, color="#526574")
    save(fig, out / "form_adherence_heatmap.png")


def chart(rows: list[dict], title: str, subtitle: str, source: str):
    fig, ax = plt.subplots(figsize=(11.5, max(6.0, 2.6 + 0.58 * len(rows))))
    fig.subplots_adjust(left=0.29, right=0.93, top=0.73, bottom=0.17)
    fig.text(0.04, 0.94, title, fontsize=20, weight="bold", color="#17364B")
    fig.text(0.04, 0.875, subtitle, fontsize=11, color="#526574")
    fig.text(0.04, 0.045, f"Source: {source}", fontsize=9, color="#526574")
    ax.set_yticks(range(len(rows)), [MODEL_LABELS.get(r["model"], r["model"]) for r in rows])
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#E5EAF0", linewidth=0.8)
    ax.tick_params(axis="both", length=0, pad=9)
    for spine in ax.spines.values():
        spine.set_visible(False)
    return fig, ax


def save(fig, path: Path) -> None:
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"wrote {path}")


def plot_results(rows: list[dict], out: Path, source: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    positions = list(range(len(rows)))

    fig, ax = chart(rows, "Collapse index by model",
                    "Lower CCI indicates less measured repetition. Bars show weighted contributions.", source)
    left = [0.0] * len(rows)
    for key, label, color in COMPONENTS:
        values = [r[f"{key}_cci_contribution"] for r in rows]
        ax.barh(positions, values, left=left, height=0.55, color=color, label=label)
        left = [a + b for a, b in zip(left, values)]
    maximum = max(5, math.ceil(max(r["cci"] for r in rows) * 1.13 / 5) * 5)
    ax.set_xlim(0, maximum)
    for y, row in enumerate(rows):
        ax.text(row["cci"] + maximum * 0.015, y, f"{row['cci']:.2f}", va="center", weight="bold")
    ax.set_xlabel("CCI points (0–100 scale)", labelpad=12)
    fig.legend(loc="upper left", bbox_to_anchor=(0.28, 0.835), ncol=3,
               frameon=False, fontsize=9, handlelength=1.4, columnspacing=1.4)
    save(fig, out / "cci_comparison.png")

    fig, ax = chart(rows, "Prompt adherence by model",
                    "Form checks use structural rules. Subject checks require a subject-word match.", source)
    for field, label, offset, color in (
        ("form_adherence", "Form adherence", -0.17, "#285878"),
        ("subject_adherence", "Subject adherence", 0.17, "#168B87"),
    ):
        values = [100 * r[field] for r in rows]
        ys = [y + offset for y in positions]
        ax.barh(ys, values, height=0.27, label=label, color=color)
        for y, value in zip(ys, values):
            ax.text(value + 1.2, y, f"{value:.1f}%", va="center", fontsize=9)
    ax.axvline(80, color="#8B6335", linewidth=1.3, linestyle="--", label="80% flag threshold")
    ax.set_xlim(0, 113)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.set_xlabel("Share of poems passing the check", labelpad=12)
    fig.legend(loc="upper left", bbox_to_anchor=(0.28, 0.835), ncol=3,
               frameon=False, fontsize=9, handlelength=1.4, columnspacing=1.4)
    save(fig, out / "adherence_comparison.png")

    fig, ax = chart(rows, "Most common content word by model",
                    "Each bar shows that model's top word. Counted at most once per poem.", source)
    values = [100 * r["top_word_share"] for r in rows]
    ax.barh(positions, values, height=0.55, color="#168B87")
    ax.set_yticks(positions, [f"{MODEL_LABELS.get(r['model'], r['model'])}\n“{r['top_word']}”" for r in rows])
    maximum = max(5, math.ceil(max(values) * 1.18 / 5) * 5)
    ax.set_xlim(0, maximum)
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    for y, value in enumerate(values):
        ax.text(value + maximum * 0.015, y, f"{value:.1f}%", va="center", weight="bold")
    ax.set_xlabel("Share of poems containing the word", labelpad=12)
    save(fig, out / "top_words.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, default=Path("reports/final_scores.csv"))
    parser.add_argument("--scores", type=Path, default=Path("data/scores/full"),
                        help="metric profiles for the CSV models, used for the form-adherence heatmap")
    parser.add_argument("--out", type=Path, default=Path("reports/figures"))
    args = parser.parse_args()
    try:
        rows = load_results(args.input)
        form_rates = load_form_rates(rows, args.scores)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    plot_results(rows, args.out, args.input.name)
    plot_form_adherence(rows, form_rates, args.out, args.scores.as_posix())


if __name__ == "__main__":
    main()
