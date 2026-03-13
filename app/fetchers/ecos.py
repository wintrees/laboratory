"""Fetcher for Bank of Korea ECOS API."""

from __future__ import annotations

from dataclasses import dataclass

from app.fetchers.http_client import get_json
from app.models import SeriesPoint


@dataclass
class EcosFetcher:
    """Fetches time series from ECOS and normalizes records."""

    api_key: str
    timeout_sec: int = 20

    def fetch(self, *, code: str, source_series_id: str, unit: str) -> list[SeriesPoint]:
        """Fetch one ECOS series and normalize to SeriesPoint list."""
        stat_code, item_code = source_series_id.split("/")
        url = (
            "https://ecos.bok.or.kr/api/StatisticSearch/"
            f"{self.api_key}/json/kr/1/10000/{stat_code}/D/19900101/20991231/{item_code}"
        )

        payload = get_json(url, timeout_sec=self.timeout_sec)
        rows = payload.get("StatisticSearch", {}).get("row", [])

        points: list[SeriesPoint] = []
        for row in rows:
            time = str(row.get("TIME", ""))
            data_value = row.get("DATA_VALUE")
            if not time or data_value in (None, ""):
                continue

            date_iso = f"{time[:4]}-{time[4:6]}-{time[6:8]}"
            points.append(
                SeriesPoint(
                    series_code=code,
                    metric_date=date_iso,
                    value=float(data_value),
                    unit=unit,
                    source_type="ecos",
                    source_name="Bank of Korea ECOS",
                )
            )
        return points
