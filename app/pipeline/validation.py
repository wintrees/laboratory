"""Basic validation rules for normalized time series."""

from __future__ import annotations

from datetime import datetime

from app.models import SeriesPoint


def validate_points(points: list[SeriesPoint]) -> tuple[list[SeriesPoint], list[str]]:
    """Validate points and return (valid_points, error_messages)."""
    errors: list[str] = []
    valid: list[SeriesPoint] = []

    for point in points:
        try:
            datetime.strptime(point.metric_date, "%Y-%m-%d")
        except ValueError:
            errors.append(f"invalid_date:{point.series_code}:{point.metric_date}")
            continue

        if point.value != point.value:  # NaN guard
            errors.append(f"nan_value:{point.series_code}:{point.metric_date}")
            continue

        valid.append(point)

    return valid, errors
