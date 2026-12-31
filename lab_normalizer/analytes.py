"""Analyte catalogue: canonical units, conversions and aliases.

Each analyte has one canonical unit.  Reports from different labs
arrive in different units (glucose in mg/dL in one lab, mmol/L in
another), so every value is converted with a deterministic factor
before it enters a timeline.  Conversion factors are the standard
clinical-chemistry factors; they are data, not diagnosis.

Reference ranges are stored only as printed-range metadata so a
reviewer can see what the report itself claimed.  This package does
not interpret values against them.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Analyte:
    """One measurable quantity and how to normalise it."""

    name: str
    canonical_unit: str
    #: unit (lower-cased) -> multiplier into the canonical unit
    factors: dict[str, float]
    #: unit -> constant added after scaling (HbA1c IFCC -> NGSP)
    offsets: dict[str, float] = field(default_factory=dict)
    aliases: tuple[str, ...] = field(default_factory=tuple)
    #: Typical adult reference interval as printed on many reports,
    #: kept for display context only.
    printed_reference: str = ""


ANALYTES: dict[str, Analyte] = {
    "glucose": Analyte(
        name="glucose",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 18.01559},
        aliases=("fasting glucose", "blood sugar", "fbs", "fasting blood sugar",
                 "random glucose", "rbs"),
        printed_reference="70-100 mg/dL (fasting)",
    ),
    "cholesterol": Analyte(
        name="cholesterol",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 38.67},
        aliases=("total cholesterol", "chol"),
        printed_reference="<200 mg/dL",
    ),
    "hdl": Analyte(
        name="hdl",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 38.67},
        aliases=("hdl cholesterol", "hdl-c"),
        printed_reference=">40 mg/dL",
    ),
    "ldl": Analyte(
        name="ldl",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 38.67},
        aliases=("ldl cholesterol", "ldl-c"),
        printed_reference="<100 mg/dL",
    ),
    "triglycerides": Analyte(
        name="triglycerides",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 88.57},
        aliases=("tg", "triglyceride"),
        printed_reference="<150 mg/dL",
    ),
    "creatinine": Analyte(
        name="creatinine",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "umol/l": 0.011312, "µmol/l": 0.011312,
                 "mmol/l": 11.312},
        aliases=("serum creatinine", "creat"),
        printed_reference="0.7-1.3 mg/dL",
    ),
    "hemoglobin": Analyte(
        name="hemoglobin",
        canonical_unit="g/dL",
        factors={"g/dl": 1.0, "g/l": 0.1, "mmol/l": 1.611},
        aliases=("hb", "haemoglobin", "hgb"),
        printed_reference="13-17 g/dL",
    ),
    "urea": Analyte(
        name="urea",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 6.006},
        aliases=("blood urea", "bun"),
        printed_reference="15-40 mg/dL",
    ),
    "uric_acid": Analyte(
        name="uric_acid",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "umol/l": 0.01681, "µmol/l": 0.01681},
        aliases=("uric acid",),
        printed_reference="3.5-7.2 mg/dL",
    ),
    "calcium": Analyte(
        name="calcium",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "mmol/l": 4.008},
        aliases=("serum calcium", "ca"),
        printed_reference="8.5-10.5 mg/dL",
    ),
    "bilirubin": Analyte(
        name="bilirubin",
        canonical_unit="mg/dL",
        factors={"mg/dl": 1.0, "umol/l": 0.05848, "µmol/l": 0.05848},
        aliases=("total bilirubin", "bilirubin total"),
        printed_reference="0.1-1.2 mg/dL",
    ),
    "hba1c": Analyte(
        name="hba1c",
        canonical_unit="%",
        factors={"%": 1.0, "mmol/mol": 0.09148},
        offsets={"mmol/mol": 2.152},
        aliases=("hb a1c", "glycated hemoglobin", "glycosylated hemoglobin"),
        printed_reference="<5.7 %",
    ),
}

#: alias (lower-cased) -> canonical analyte name
ALIASES: dict[str, str] = {}
for _analyte in ANALYTES.values():
    ALIASES[_analyte.name] = _analyte.name
    ALIASES[_analyte.name.replace("_", " ")] = _analyte.name
    for _alias in _analyte.aliases:
        ALIASES[_alias] = _analyte.name


def resolve_analyte(name: str) -> str | None:
    """Canonical analyte name for a printed label, or None."""
    if not name:
        return None
    cleaned = " ".join(name.strip().lower().split())
    return ALIASES.get(cleaned)


def normalize(analyte: str, value: float, unit: str | None):
    """Convert *value* into the canonical unit.

    Returns ``(normalized_value, canonical_unit)``; the value is
    ``None`` when the unit is missing or unsupported, so callers can
    flag the row for review instead of guessing.
    """
    info = ANALYTES.get(analyte)
    if info is None:
        return None, None
    if not unit:
        return None, info.canonical_unit
    key = unit.strip().lower()
    factor = info.factors.get(key)
    if factor is None:
        return None, info.canonical_unit
    return round(value * factor + info.offsets.get(key, 0.0), 2), info.canonical_unit


def supported_units(analyte: str) -> list[str]:
    info = ANALYTES.get(analyte)
    return sorted(info.factors) if info else []
