"""Timeline building over normalised records.

Records from several labs and several dates are grouped by analyte,
sorted by date, and summarised with first-to-last and
previous-to-latest change.  Direction words (``up`` / ``down`` /
``flat``) describe arithmetic only -- whether a change is good or
bad is a clinical judgement this package does not make.
"""

from __future__ import annotations

from collections import defaultdict


def _trend(points: list[dict]) -> dict | None:
    if len(points) < 2:
        return None
    first, last = points[0]["value"], points[-1]["value"]
    previous = points[-2]["value"]
    delta = round(last - first, 2)
    recent_delta = round(last - previous, 2)
    return {
        "delta": delta,
        "pct_change": round(delta / first * 100, 1) if first else None,
        "direction": "up" if delta > 0 else "down" if delta < 0 else "flat",
        "recent_delta": recent_delta,
        "recent_direction": (
            "up" if recent_delta > 0 else "down" if recent_delta < 0 else "flat"
        ),
        "min": min(point["value"] for point in points),
        "max": max(point["value"] for point in points),
        "count": len(points),
    }


def timeline(records: list[dict]) -> dict:
    """Group normalised records into per-analyte dated series."""
    grouped: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        if record.get("analyte") and record.get("normalized_value") is not None:
            grouped[record["analyte"]].append(record)

    result: dict[str, dict] = {}
    for analyte, rows in grouped.items():
        rows = sorted(rows, key=lambda row: row.get("date") or "")
        points = [
            {
                "date": row.get("date"),
                "value": row["normalized_value"],
                "unit": row["canonical_unit"],
                "confidence": row.get("confidence", "high"),
            }
            for row in rows
        ]
        result[analyte] = {"points": points, "trend": _trend(points)}
    return result


def latest_values(records: list[dict]) -> dict:
    """Most recent normalised value per analyte."""
    series = timeline(records)
    latest = {}
    for analyte, data in series.items():
        if data["points"]:
            latest[analyte] = data["points"][-1]
    return latest


def chart_data(records: list[dict], analyte: str) -> dict:
    """Labels/values structure for plotting one analyte over time."""
    points = timeline(records).get(analyte, {}).get("points", [])
    return {
        "analyte": analyte,
        "labels": [point["date"] for point in points],
        "values": [point["value"] for point in points],
        "unit": points[0]["unit"] if points else None,
    }
