"""Parsing of lab-report text into structured records.

Accepted line shapes (one result per line)::

    Glucose: 180 mg/dL 2026-01-10
    Total Cholesterol 5.2 mmol/L 10/01/2026
    Hb - 135 g/L
    Creatinine: 106 umol/L (2026-01-10)

A header line such as ``Date: 2026-01-10`` or ``Report Date:
10/01/2026`` sets the date for following lines that carry none.
Anything that cannot be parsed cleanly is kept as a record with
low-confidence flags -- rows are never silently dropped, because a
missing result in a timeline is itself important information for
the human reviewer.
"""

from __future__ import annotations

import re
from datetime import datetime

from .analytes import normalize, resolve_analyte

DISCLAIMER = (
    "Non-diagnostic data structuring only. Values are normalized copies "
    "of lab reports; consult a qualified clinician for interpretation."
)

_UNIT = r"mg/dL|mmol/L|mmol/mol|g/dL|g/L|umol/L|µmol/L|%"
_DATE = r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}-\d{2}-\d{4}"

LINE = re.compile(
    r"(?P<name>[A-Za-z][A-Za-z0-9 /]*?)"
    r"(?:\s*[:\-]\s*|\s+)"
    r"(?P<value>\d+(?:\.\d+)?)"
    r"\s*(?P<unit>" + _UNIT + r")?"
    r"\s*\(?(?P<date>" + _DATE + r")?\)?",
    re.IGNORECASE,
)

_HEADER_DATE = re.compile(
    r"^(?:report\s+)?date\s*[:\-]\s*\(?(?P<date>" + _DATE + r")\)?",
    re.IGNORECASE,
)

# '?' / '~' placeholders, or a letter that looks like a digit inside a
# number (e.g. "18O").  Plain "mmol/L" must not match.
_OCR_SUSPECT = re.compile(r"[?~]|(?<=\d)[OolI](?=\d)|(?<=\d)[OolI]\b")


def parse_date(text: str | None) -> str | None:
    """Normalise a date string to ISO ``YYYY-MM-DD`` (or None)."""
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _parse_line(line: str, default_date: str | None) -> dict:
    match = LINE.search(line)
    if not match:
        return {
            "raw": line,
            "analyte": None,
            "value": None,
            "unit": None,
            "normalized_value": None,
            "canonical_unit": None,
            "date": default_date,
            "flags": ["unparseable"],
            "confidence": "low",
        }

    printed_name = match.group("name").strip()
    analyte = resolve_analyte(printed_name)
    value = float(match.group("value"))
    unit = match.group("unit")
    date = parse_date(match.group("date")) or default_date

    flags: list[str] = []
    if analyte is None:
        flags.append("unknown_analyte")
    if not unit:
        flags.append("missing_unit_low_confidence")
    if not date:
        flags.append("missing_date_low_confidence")
    if _OCR_SUSPECT.search(line):
        flags.append("possible_ocr_error_low_confidence")

    normalized, canonical = (None, None)
    if analyte is not None:
        normalized, canonical = normalize(analyte, value, unit)
        if unit and normalized is None:
            flags.append("unsupported_unit_low_confidence")

    return {
        "raw": line,
        "analyte": analyte if analyte is not None else printed_name.lower(),
        "value": value,
        "unit": unit,
        "normalized_value": normalized,
        "canonical_unit": canonical,
        "date": date,
        "flags": flags,
        "confidence": "low" if flags else "high",
    }


def parse_report(text: str, default_date: str | None = None) -> list[dict]:
    """Parse a whole report (many lines) into structured records."""
    records: list[dict] = []
    current_date = parse_date(default_date) if default_date else None

    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        header = _HEADER_DATE.match(line)
        if header:
            current_date = parse_date(header.group("date")) or current_date
            continue
        records.append(_parse_line(line, current_date))

    return records


def review_queue(records: list[dict]) -> list[dict]:
    """Records a human should check before trusting the timeline."""
    return [record for record in records if record.get("confidence") == "low"]
