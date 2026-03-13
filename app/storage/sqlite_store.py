"""SQLite storage layer for normalized series and ingestion logs."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.models import FetchResult, SeriesPoint


def ensure_schema(db_path: Path) -> None:
    """Create required tables if they do not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS macro_series_daily (
              series_code TEXT NOT NULL,
              metric_date TEXT NOT NULL,
              value REAL NOT NULL,
              unit TEXT,
              source_type TEXT NOT NULL,
              source_name TEXT,
              PRIMARY KEY (series_code, metric_date)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS data_fetch_log (
              log_id INTEGER PRIMARY KEY AUTOINCREMENT,
              series_code TEXT NOT NULL,
              source_type TEXT NOT NULL,
              fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              status TEXT NOT NULL,
              row_count INTEGER NOT NULL,
              message TEXT
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_macro_metric_date ON macro_series_daily(metric_date)"
        )


def upsert_series_points(db_path: Path, points: list[SeriesPoint]) -> int:
    """Upsert normalized points into macro_series_daily table."""
    if not points:
        return 0

    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO macro_series_daily (
              series_code, metric_date, value, unit, source_type, source_name
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(series_code, metric_date)
            DO UPDATE SET
              value=excluded.value,
              unit=excluded.unit,
              source_type=excluded.source_type,
              source_name=excluded.source_name
            """,
            [
                (
                    p.series_code,
                    p.metric_date,
                    p.value,
                    p.unit,
                    p.source_type,
                    p.source_name,
                )
                for p in points
            ],
        )
    return len(points)


def insert_fetch_log(db_path: Path, result: FetchResult) -> None:
    """Insert one fetch run status record."""
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO data_fetch_log (series_code, source_type, status, row_count, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                result.series_code,
                result.source_type,
                result.status,
                result.row_count,
                result.message,
            ),
        )
