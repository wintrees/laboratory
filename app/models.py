"""Shared data models for normalized series and ingestion results."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SeriesPoint:
    """Normalized single point in a macro/market time series."""

    series_code: str
    metric_date: str  # ISO date YYYY-MM-DD
    value: float
    unit: str
    source_type: str  # ecos | fred | manual_csv
    source_name: str


@dataclass(frozen=True)
class FetchResult:
    """Result status for one configured series fetch run."""

    series_code: str
    source_type: str
    status: str  # success | failed | partial
    row_count: int
    message: str
