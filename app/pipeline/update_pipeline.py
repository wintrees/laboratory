"""End-to-end ingestion pipeline with graceful per-source isolation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.fetchers.ecos import EcosFetcher
from app.fetchers.fred import FredFetcher
from app.fetchers.manual_csv import ManualCsvFetcher
from app.models import FetchResult
from app.pipeline.validation import validate_points
from app.storage.sqlite_store import ensure_schema, insert_fetch_log, upsert_series_points


def _build_fetcher(source: str, *, ecos_key: str | None, fred_key: str | None) -> Any:
    """Create concrete fetcher instance by source type."""
    if source == "ecos":
        if not ecos_key:
            raise ValueError("Missing ECOS API key")
        return EcosFetcher(api_key=ecos_key)
    if source == "fred":
        if not fred_key:
            raise ValueError("Missing FRED API key")
        return FredFetcher(api_key=fred_key)
    if source == "manual_csv":
        return ManualCsvFetcher()
    raise ValueError(f"Unsupported source type: {source}")


def run_update(
    *,
    series_config: list[dict[str, Any]],
    db_path: Path,
    ecos_api_key: str | None,
    fred_api_key: str | None,
) -> list[FetchResult]:
    """Run all configured series updates and return per-series result logs."""
    ensure_schema(db_path)
    results: list[FetchResult] = []

    for item in series_config:
        code = str(item["code"])
        source = str(item["source"])
        source_series_id = str(item["source_series_id"])
        unit = str(item.get("unit", ""))

        try:
            fetcher = _build_fetcher(source, ecos_key=ecos_api_key, fred_key=fred_api_key)
            points = fetcher.fetch(code=code, source_series_id=source_series_id, unit=unit)
            valid_points, validation_errors = validate_points(points)

            count = upsert_series_points(db_path, valid_points)
            status = "success" if not validation_errors else "partial"
            message = (
                "ok"
                if not validation_errors
                else f"validation_errors={len(validation_errors)}"
            )
            result = FetchResult(
                series_code=code,
                source_type=source,
                status=status,
                row_count=count,
                message=message,
            )
        except Exception as exc:  # graceful isolation by series
            result = FetchResult(
                series_code=code,
                source_type=source,
                status="failed",
                row_count=0,
                message=str(exc),
            )

        insert_fetch_log(db_path, result)
        results.append(result)

    return results
