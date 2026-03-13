"""Fetcher for FRED API."""

from __future__ import annotations

from dataclasses import dataclass

from app.fetchers.http_client import get_json
from app.models import SeriesPoint


@dataclass
class FredFetcher:
    """Fetches a series from FRED and normalizes records."""

    api_key: str
    timeout_sec: int = 20

    def fetch(self, *, code: str, source_series_id: str, unit: str) -> list[SeriesPoint]:
        """Fetch one FRED series and normalize to SeriesPoint list."""
        url = "https://api.stlouisfed.org/fred/series/observations"
        payload = get_json(
            url,
            params={
                "series_id": source_series_id,
                "api_key": self.api_key,
                "file_type": "json",
                "observation_start": "1990-01-01",
            },
            timeout_sec=self.timeout_sec,
        )
        observations = payload.get("observations", [])

        points: list[SeriesPoint] = []
        for obs in observations:
            value = obs.get("value")
            date = obs.get("date")
            if not date or value in (None, "", "."):
                continue

            points.append(
                SeriesPoint(
                    series_code=code,
                    metric_date=str(date),
                    value=float(value),
                    unit=unit,
                    source_type="fred",
                    source_name="FRED",
                )
            )

        return points
