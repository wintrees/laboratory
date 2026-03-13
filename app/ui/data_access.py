"""SQLite read helpers for Streamlit dashboard pages."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class LatestPoint:
    """Latest and previous point for a series."""

    series_code: str
    latest_date: str | None
    latest_value: float | None
    prev_date: str | None
    prev_value: float | None


def _connect(db_path: Path) -> sqlite3.Connection:
    """Create sqlite connection for reading."""
    return sqlite3.connect(db_path)


def get_series_df(db_path: Path, series_code: str, limit: int = 365) -> pd.DataFrame:
    """Load one series from macro_series_daily ordered by date ascending."""
    query = """
        SELECT series_code, metric_date, value, unit, source_type, source_name
        FROM macro_series_daily
        WHERE series_code = ?
        ORDER BY metric_date DESC
        LIMIT ?
    """
    with _connect(db_path) as conn:
        df = pd.read_sql_query(query, conn, params=(series_code, limit))

    if df.empty:
        return df

    df = df.sort_values("metric_date").reset_index(drop=True)
    return df


def get_latest_point(db_path: Path, series_code: str) -> LatestPoint:
    """Return latest and previous point for quick KPI widgets."""
    query = """
        SELECT metric_date, value
        FROM macro_series_daily
        WHERE series_code = ?
        ORDER BY metric_date DESC
        LIMIT 2
    """
    with _connect(db_path) as conn:
        rows = conn.execute(query, (series_code,)).fetchall()

    if not rows:
        return LatestPoint(series_code, None, None, None, None)

    latest_date, latest_value = rows[0]
    if len(rows) == 1:
        return LatestPoint(series_code, latest_date, float(latest_value), None, None)

    prev_date, prev_value = rows[1]
    return LatestPoint(
        series_code,
        latest_date,
        float(latest_value),
        prev_date,
        float(prev_value),
    )


def get_all_series_latest(db_path: Path) -> pd.DataFrame:
    """Load latest row per series for overview tables."""
    query = """
        SELECT m.series_code, m.metric_date, m.value, m.unit, m.source_type, m.source_name
        FROM macro_series_daily m
        INNER JOIN (
            SELECT series_code, MAX(metric_date) AS max_date
            FROM macro_series_daily
            GROUP BY series_code
        ) x
        ON m.series_code = x.series_code AND m.metric_date = x.max_date
        ORDER BY m.series_code
    """
    with _connect(db_path) as conn:
        return pd.read_sql_query(query, conn)


def get_data_freshness(db_path: Path) -> tuple[str | None, str | None]:
    """Return max metric_date and max fetched_at from logs."""
    with _connect(db_path) as conn:
        max_metric_date = conn.execute(
            "SELECT MAX(metric_date) FROM macro_series_daily"
        ).fetchone()[0]
        max_fetched_at = conn.execute(
            "SELECT MAX(fetched_at) FROM data_fetch_log"
        ).fetchone()[0]

    return max_metric_date, max_fetched_at


def get_recent_fetch_logs(db_path: Path, limit: int = 20) -> pd.DataFrame:
    """Load recent fetch logs for status view."""
    query = """
        SELECT log_id, series_code, source_type, fetched_at, status, row_count, message
        FROM data_fetch_log
        ORDER BY log_id DESC
        LIMIT ?
    """
    with _connect(db_path) as conn:
        return pd.read_sql_query(query, conn, params=(limit,))
