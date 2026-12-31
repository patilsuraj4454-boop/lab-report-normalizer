"""Command-line interface.

Examples:
    python3 -m lab_normalizer --demo
    python3 -m lab_normalizer --file data/sample_report.txt
    python3 -m lab_normalizer --file data/sample_report.txt --format csv
    python3 -m lab_normalizer --text "Glucose: 8.9 mmol/L 2026-02-10"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .report import SAMPLE, build_report, records_to_csv, report_to_json, report_to_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab-normalizer",
        description="Normalise lab report units and build a timeline. "
        "Non-diagnostic data structuring only.",
    )
    parser.add_argument("--file", help="read report text from this file")
    parser.add_argument("--text", help="report text passed directly")
    parser.add_argument("--date", help="default date (YYYY-MM-DD) for undated lines")
    parser.add_argument(
        "--format",
        choices=["json", "csv", "text"],
        default="json",
        help="output format",
    )
    parser.add_argument("--demo", action="store_true", help="run on sample data")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.demo:
        text = SAMPLE
    elif args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    elif args.text:
        text = args.text.replace("\\n", "\n")
    else:
        build_parser().print_help()
        return 2

    report = build_report(text, default_date=args.date)
    if args.format == "csv":
        print(records_to_csv(report["records"]), end="")
    elif args.format == "text":
        print(report_to_text(report))
    else:
        print(report_to_json(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
