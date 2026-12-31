"""Report assembly and export (JSON / CSV / text)."""

from __future__ import annotations

import csv
import io
import json

from .parser import DISCLAIMER, parse_report, review_queue
from .forecast import forecast_timeline
from .timeline import latest_values, timeline

CSV_FIELDS = [
    "date",
    "analyte",
    "value",
    "unit",
    "normalized_value",
    "canonical_unit",
    "confidence",
    "flags",
]


def build_report(text: str, default_date: str | None = None) -> dict:
    """Full structured report for one block of report text."""
    records = parse_report(text, default_date=default_date)
    return {
        "disclaimer": DISCLAIMER,
        "records": records,
        "timeline": timeline(records),
        "forecast": forecast_timeline(timeline(records)),
        "latest": latest_values(records),
        "review_queue": review_queue(records),
        "summary": {
            "total_records": len(records),
            "high_confidence": sum(
                1 for record in records if record["confidence"] == "high"
            ),
            "low_confidence": sum(
                1 for record in records if record["confidence"] == "low"
            ),
            "analytes": sorted(
                {record["analyte"] for record in records if record["analyte"]}
            ),
        },
    }


def records_to_csv(records: list[dict]) -> str:
    """CSV text with one row per record (flags joined by ';')."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for record in records:
        row = {field: record.get(field) for field in CSV_FIELDS}
        row["flags"] = ";".join(record.get("flags", []))
        writer.writerow(row)
    return buffer.getvalue()


def report_to_json(report: dict, indent: int = 2) -> str:
    return json.dumps(report, indent=indent, ensure_ascii=False)


def report_to_text(report: dict) -> str:
    """Short human-readable summary (values only, no interpretation)."""
    lines = [DISCLAIMER, ""]
    for analyte, point in sorted(report["latest"].items()):
        lines.append(
            f"{analyte}: {point['value']} {point['unit']} on {point['date']}"
        )
    queue = report["review_queue"]
    if queue:
        lines.append("")
        lines.append(f"Needs review ({len(queue)}):")
        for record in queue:
            lines.append(f"  - {record['raw']}  [{', '.join(record['flags'])}]")
    return "\n".join(lines)


SAMPLE = """Date: 2026-01-10
Glucose: 180 mg/dL
Total Cholesterol: 5.2 mmol/L
Creatinine: 106 umol/L
Hemoglobin: 135 g/L
Glucose: 8.9 mmol/L 2026-02-10
HbA1c: 53 mmol/mol 2026-02-10
Glucose: 150 2026-03-10"""
