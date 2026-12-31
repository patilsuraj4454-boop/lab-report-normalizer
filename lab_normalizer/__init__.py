"""Multi-lab report unit normalizer and timeline structurer.

Non-diagnostic: values are structured and converted between units;
nothing here interprets a result or gives medical advice.

Public API:
    parse_report(text)     -- structured records with confidence flags
    timeline(records)      -- per-analyte dated series + trend
    normalize(...)         -- single value conversion
    build_report(text)     -- records + timeline + review queue
"""

from .analytes import ANALYTES, ALIASES, normalize, resolve_analyte
from .forecast import forecast_series, forecast_timeline, linear_regression
from .parser import DISCLAIMER, parse_date, parse_report, review_queue
from .report import SAMPLE, build_report, records_to_csv
from .timeline import chart_data, latest_values, timeline

__all__ = [
    "ANALYTES",
    "ALIASES",
    "DISCLAIMER",
    "SAMPLE",
    "normalize",
    "resolve_analyte",
    "parse_date",
    "parse_report",
    "review_queue",
    "timeline",
    "latest_values",
    "chart_data",
    "build_report",
    "records_to_csv",
    "forecast_series",
    "forecast_timeline",
    "linear_regression",
]

__version__ = "1.0.0"
