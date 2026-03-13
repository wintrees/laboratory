"""Sample update script for MVP data ingestion."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_series_config, load_settings
from app.pipeline.update_pipeline import run_update


def main() -> None:
    """Load settings/config and run ingestion update."""
    settings = load_settings()
    series_config = load_series_config(Path("config/sources.json"))

    results = run_update(
        series_config=series_config,
        db_path=settings.sqlite_db_path,
        ecos_api_key=settings.ecos_api_key,
        fred_api_key=settings.fred_api_key,
    )

    for result in results:
        print(
            f"[{result.status}] code={result.series_code} source={result.source_type} "
            f"rows={result.row_count} msg={result.message}"
        )


if __name__ == "__main__":
    main()
