"""Stage 4 (Task 4): build reports/report.md and figures from the score files.

    python scripts/build_report.py --scores data/scores --out reports/report.md
"""

from __future__ import annotations

import argparse

from collapse.report.report import build_report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None, help="unused for now; kept for the shared CLI convention")
    ap.add_argument("--scores", default="data/scores")
    ap.add_argument("--out", default="reports/report.md")
    ap.add_argument("--figures", default="reports/figures")
    args = ap.parse_args()
    build_report(args.scores, args.out, args.figures)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
