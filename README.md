# Multi-Lab Report Unit-Normalizer & Timeline Structurer

Parse lab-report text from different labs, convert every value into one
canonical unit per analyte, and build a dated timeline — flagging
anything uncertain for human review instead of guessing.

> **Non-diagnostic data structuring only.** Values are normalised copies
> of lab reports. This tool does not interpret results or provide
> medical advice; consult a qualified clinician for interpretation.
> Trend direction (`up` / `down` / `flat`) is arithmetic only.

Python 3.10+, standard library only. No network calls.

## Quick start

```bash
cd 12-lab-report-normalizer

python3 -m lab_normalizer --demo
python3 -m lab_normalizer --file data/sample_report.txt
python3 -m lab_normalizer --file data/sample_report.txt --format csv
python3 -m lab_normalizer --file data/sample_report.txt --format text
python3 -m lab_normalizer --text "Glucose: 8.9 mmol/L 2026-02-10"
python3 -m unittest discover -s tests -v
python3 -m unittest -v          # original top-level tests
```

## Input format

One result per line. A `Date:` header applies to following undated
lines; dates may be `YYYY-MM-DD` or Indian `DD/MM/YYYY`.

```
Date: 2026-01-10
Glucose: 180 mg/dL
Total Cholesterol: 5.2 mmol/L
Creatinine: 106 umol/L
Hemoglobin: 135 g/L
Glucose: 8.9 mmol/L 2026-02-10
HbA1c: 53 mmol/mol 2026-02-10
Glucose: 150 2026-03-10
```

The last line has no unit, so it is kept with
`missing_unit_low_confidence` and lands in the review queue — rows are
never silently dropped.

## Supported analytes

| Analyte | Canonical unit | Also accepted |
|---|---|---|
| glucose (fasting glucose, blood sugar, FBS…) | mg/dL | mmol/L |
| cholesterol / HDL / LDL | mg/dL | mmol/L |
| triglycerides | mg/dL | mmol/L |
| creatinine | mg/dL | µmol/L, mmol/L |
| hemoglobin (Hb, haemoglobin) | g/dL | g/L, mmol/L |
| urea / BUN | mg/dL | mmol/L |
| uric acid | mg/dL | µmol/L |
| calcium | mg/dL | mmol/L |
| bilirubin | mg/dL | µmol/L |
| HbA1c | % (NGSP) | mmol/mol (IFCC, affine conversion) |

Conversion factors are the standard clinical-chemistry factors and live
as data in `lab_normalizer/analytes.py`, together with aliases and the
reference interval as commonly printed on reports (display context
only — values are not judged against it).

## Confidence flags

Each record carries `confidence: "high" | "low"` and a `flags` list:

- `missing_unit_low_confidence`
- `missing_date_low_confidence`
- `unknown_analyte`
- `unsupported_unit_low_confidence`
- `possible_ocr_error_low_confidence`
- `unparseable`

Low-confidence records are collected into `review_queue` in the report
so a human checks them before the timeline is trusted.

## Library use

```python
from lab_normalizer import build_report, parse_report, timeline

report = build_report(open("data/sample_report.txt").read())
report["latest"]["glucose"]        # most recent normalised value
report["timeline"]["glucose"]      # dated points + trend delta/%/direction
report["review_queue"]             # rows needing a human check
report["summary"]                  # counts by confidence, analyte list
```

The original single-module API still works: `from lab import
parse_report, timeline, normalize, DISCLAIMER`, and `python3 lab.py`
runs the demo.

## Project layout

```
12-lab-report-normalizer/
├── lab.py                      # backward-compatible entry point
├── lab_normalizer/
│   ├── __init__.py             # public API
│   ├── __main__.py             # python3 -m lab_normalizer
│   ├── analytes.py             # catalogue, aliases, conversions
│   ├── parser.py               # report text -> records + flags
│   ├── timeline.py             # per-analyte series, trend, chart data
│   ├── report.py               # report assembly, CSV/JSON/text export
│   └── cli.py                  # command-line interface
├── data/sample_report.txt
├── tests/test_lab_normalizer.py
└── test_lab.py                 # original tests
```

## Roadmap

- PDF/OCR front end feeding the same parser, with per-field OCR
  confidence merged into the flags.
- More analytes (thyroid, liver enzymes, electrolytes) and
  lab-specific header templates.
- Patient-consented export formats (FHIR Observation bundles).

## Web dashboard

Open `dashboard.html` in a browser. It is a single offline file with inline CSS/JavaScript for report normalization, timeline charts, trends, unit conversion, and review flags. Non-diagnostic only.
## Quickstart (web app)

```bash
git clone <repo-url>
cd 12-lab-report-normalizer
python3 app.py
# open http://localhost:8000
```

Docker:

```bash
docker build -t 12-lab-report-normalizer .
docker run --rm -p 8000:8000 12-lab-report-normalizer
```

## Local ML: trend forecast and outliers

Each analyte series with at least two dated points gets an ordinary
least-squares fit over time (`lab_normalizer/forecast.py`, standard
library only): slope per 30 days, R-squared, a next-point forecast
(default 30 days ahead) and outlier points with |z-score| >= 2.
`POST /api/normalize` includes a `forecast` section, and
`POST /api/forecast {"text": "...", "horizon_days": 30}` returns
forecasts on their own. Arithmetic only -- non-diagnostic.


## Production notes

This live-wired MVP runs locally with `python3 app.py`; the dashboard calls the real `/api/*` endpoints, `/health` reports status, and `HOST`/`PORT`/`MAX_BODY_BYTES` configure the server. Enterprise production still requires OCR/PDF ingestion, EHR/FHIR integration, SSO and clinical review workflows. No fake external integration is included.
