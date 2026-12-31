"""Trend forecasting and outlier scoring (stdlib only).

For each analyte series with at least two dated points, an ordinary
least-squares line is fitted over time (days since the first point).
The next-point forecast, slope per 30 days, R-squared and per-point
residual z-scores are reported.  This is arithmetic on normalised
copies of lab values only -- non-diagnostic, no interpretation.
"""
from __future__ import annotations

import math
from datetime import date


def _parse_day(text: str | None) -> date | None:
    if not text:
        return None
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def linear_regression(xs: list[float], ys: list[float]) -> dict | None:
    """Least-squares fit y = intercept + slope*x with R-squared."""
    n = len(xs)
    if n < 2:
        return None
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        return None
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = mean_y - slope * mean_x
    ss_tot = sum((y - mean_y) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot else 1.0
    return {
        "slope": slope,
        "intercept": intercept,
        "r_squared": round(r_squared, 4),
        "residual_std": math.sqrt(ss_res / n),
    }


def forecast_series(points: list[dict], horizon_days: int = 30) -> dict | None:
    """Forecast + outlier z-scores for one analyte's dated points."""
    dated = []
    for point in points:
        day = _parse_day(point.get("date"))
        if day is not None and point.get("value") is not None:
            dated.append((day, float(point["value"])))
    dated.sort()
    if len(dated) < 2:
        return None
    origin = dated[0][0]
    xs = [float((day - origin).days) for day, _ in dated]
    ys = [value for _, value in dated]
    fit = linear_regression(xs, ys)
    if fit is None:
        return None

    # Outliers: z-score of each value against the series mean/std,
    # plus residual from the fitted line for context.
    mean_y = sum(ys) / len(ys)
    variance = sum((y - mean_y) ** 2 for y in ys) / len(ys)
    std_y = math.sqrt(variance)
    outliers = []
    for (day, value), x in zip(dated, xs):
        z = (value - mean_y) / std_y if std_y else 0.0
        if abs(z) >= 2.0:
            outliers.append({
                "date": day.isoformat(),
                "value": value,
                "z_score": round(z, 3),
                "residual": round(value - (fit["intercept"] + fit["slope"] * x), 3),
            })

    last_day, _ = dated[-1]
    forecast_x = xs[-1] + horizon_days
    from datetime import timedelta

    return {
        "model": "ordinary-least-squares",
        "points_used": len(dated),
        "slope_per_30_days": round(fit["slope"] * 30, 4),
        "intercept": round(fit["intercept"], 4),
        "r_squared": fit["r_squared"],
        "residual_std": round(fit["residual_std"], 4),
        "forecast": {
            "date": (last_day + timedelta(days=horizon_days)).isoformat(),
            "horizon_days": horizon_days,
            "value": round(fit["intercept"] + fit["slope"] * forecast_x, 3),
        },
        "outliers": outliers,
    }


def forecast_timeline(timeline_data: dict, horizon_days: int = 30) -> dict:
    """Forecast every analyte in a timeline() result."""
    result = {}
    for analyte, data in (timeline_data or {}).items():
        forecast = forecast_series(data.get("points", []), horizon_days)
        if forecast is not None:
            result[analyte] = forecast
    return result
