# Korean Value Investing Dashboard (MVP)

## Data setup (ingestion/storage layer)

This repository implements MVP data ingestion/storage and dashboard views (Streamlit + static HTML snapshot).

### 1) Install dependencies

```bash
pip install -r requirements.txt
```

### 2) Configure environment

```bash
cp .env.example .env
```

Fill in:
- `ECOS_API_KEY`
- `FRED_API_KEY`
- `SQLITE_DB_PATH` (default: `data/sqlite/dashboard.db`)

### 3) Configure series mapping

Edit `config/sources.json` to control which indicators are fetched from:
- `ecos`
- `fred`
- `manual_csv`

### 4) Prepare manual CSV files

Use templates in `data/manual_templates/`:
- `kospi_valuation_sample.csv`
- `credit_spread_proxy_sample.csv`
- `export_cycle_proxy_sample.csv`

Required minimum columns for manual loader:
- `metric_date` (`YYYY-MM-DD`)
- `value`

Additional metadata columns are allowed and kept for governance at file-level.

### 5) Run update pipeline

```bash
python scripts/update_data.py
```

The pipeline:
- fetches each configured series independently,
- validates date/value fields,
- upserts normalized points to SQLite table `macro_series_daily`,
- writes per-series status to `data_fetch_log`,
- continues even if one source fails.


## Run Streamlit UI

```bash
streamlit run app/main.py
```

Pages included:
- Home
- Market
- Macro
- Korea Special
- Valuation
- Notes

The UI is context-first and educational. It is **not** a buy/sell signal board.


## Open dashboard as HTML (no server)

If you prefer opening a file directly in browser:

```bash
python scripts/build_dashboard_html.py
```

Then open:
- `dist/dashboard.html`

This is a static snapshot based on current SQLite data.
Refresh flow:
1) `python scripts/update_data.py`
2) `python scripts/build_dashboard_html.py`
3) reopen `dist/dashboard.html`
