"""Configuration utilities for data ingestion pipeline."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    ecos_api_key: str | None
    fred_api_key: str | None
    sqlite_db_path: Path


def _load_dotenv_fallback(path: Path = Path('.env')) -> None:
    """Minimal dotenv reader to avoid hard dependency at runtime.

    If python-dotenv is available, prefer it. Otherwise parse KEY=VALUE lines.
    """
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv()
        return
    except Exception:
        pass

    if not path.exists():
        return

    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip())


def load_settings() -> Settings:
    """Load environment variables and return app settings."""
    _load_dotenv_fallback()
    db_path = Path(os.getenv("SQLITE_DB_PATH", "data/sqlite/dashboard.db"))
    return Settings(
        ecos_api_key=os.getenv("ECOS_API_KEY"),
        fred_api_key=os.getenv("FRED_API_KEY"),
        sqlite_db_path=db_path,
    )


def load_series_config(path: Path) -> list[dict[str, Any]]:
    """Load series mappings from JSON config file."""
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    series = data.get("series", [])
    if not isinstance(series, list):
        raise ValueError("Invalid sources config: 'series' must be a list")

    return series
