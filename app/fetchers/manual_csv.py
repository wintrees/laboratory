"""Manual CSV loader for MVP fallback indicators."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from app.models import SeriesPoint


@dataclass
class ManualCsvFetcher:
    """Loads manual CSV with required columns: metric_date, value."""

    def fetch(self, *, code: str, source_series_id: str, unit: str) -> list[SeriesPoint]:
        """Load local CSV and normalize rows."""
        path = Path(source_series_id)
        if not path.exists():
            raise FileNotFoundError(f"Manual CSV not found: {source_series_id}")

        points: list[SeriesPoint] = []
        with path.open("r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                metric_date = str(row.get("metric_date", "")).strip()
                value = str(row.get("value", "")).strip()
                if not metric_date or not value:
                    continue

                points.append(
                    SeriesPoint(
                        series_code=code,
                        metric_date=metric_date,
                        value=float(value),
                        unit=unit,
                        source_type="manual_csv",
                        source_name=str(path.name),
                    )
                )

        return points
