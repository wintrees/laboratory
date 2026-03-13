"""Fetcher protocol and shared helpers."""

from __future__ import annotations

from typing import Protocol

from app.models import SeriesPoint


class Fetcher(Protocol):
    """Protocol for source fetchers returning normalized points."""

    def fetch(self, *, code: str, source_series_id: str, unit: str) -> list[SeriesPoint]:
        """Fetch and normalize a source series into common schema."""
