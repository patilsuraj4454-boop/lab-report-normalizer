"""Backward-compatible entry point.

The implementation lives in the :mod:`lab_normalizer` package; this
module re-exports the original names so existing imports such as
``from lab import parse_report, timeline, normalize`` keep working,
and ``python3 lab.py`` runs the demo.

Non-diagnostic data structuring only.
"""

from lab_normalizer import (  # noqa: F401
    ALIASES,
    ANALYTES,
    DISCLAIMER,
    SAMPLE,
    build_report,
    latest_values,
    normalize,
    parse_report,
    review_queue,
    timeline,
)

if __name__ == "__main__":
    from lab_normalizer.cli import main

    raise SystemExit(main(["--demo"]))
