# Korean Value Investor Dashboard (MVP) — Architecture & File Plan

## 1) Proposed project structure

```text
korean-value-dashboard/
├─ app/
│  ├─ main.py
│  ├─ config.py
│  ├─ db.py
│  ├─ models.py
│  ├─ services/
│  │  ├─ market_data_service.py
│  │  ├─ fundamentals_service.py
│  │  ├─ macro_service.py
│  │  ├─ valuation_service.py
│  │  └─ csv_import_service.py
│  ├─ repositories/
│  │  ├─ company_repository.py
│  │  ├─ fundamentals_repository.py
│  │  ├─ prices_repository.py
│  │  ├─ macro_repository.py
│  │  └─ watchlist_repository.py
│  ├─ pages/
│  │  ├─ 1_Market_Overview.py
│  │  ├─ 2_Valuation_Screener.py
│  │  ├─ 3_Company_Detail.py
│  │  ├─ 4_Watchlist.py
│  │  └─ 5_Data_Health.py
│  └─ ui/
│     ├─ components.py
│     └─ formatters.py
├─ data/
│  ├─ raw/
│  │  ├─ api/
│  │  └─ manual/
│  ├─ processed/
│  └─ sqlite/
│     └─ dashboard.db
├─ scripts/
│  ├─ init_db.py
│  ├─ ingest_api_data.py
│  ├─ ingest_manual_csv.py
│  └─ recalculate_metrics.py
├─ sql/
│  ├─ schema.sql
│  └─ seed.sql
├─ docs/
│  ├─ mvp-architecture.md
│  ├─ data_dictionary.md
│  └─ operations_runbook.md
├─ tests/
│  ├─ test_valuation_metrics.py
│  ├─ test_csv_import.py
│  └─ test_repository_queries.py
├─ .env.example
├─ requirements.txt
└─ README.md
```

---

## 2) Purpose of each folder/file

### Core app
- `app/main.py`: dashboard entrypoint and navigation shell.
- `app/config.py`: environment variables, data paths, feature flags (API on/off).
- `app/db.py`: SQLite connection/session helpers.
- `app/models.py`: shared typed models (company, metric rows, macro rows).

### Services (data/business logic)
- `services/market_data_service.py`: price/index ingestion + normalization.
- `services/fundamentals_service.py`: company financial statement ingestion.
- `services/macro_service.py`: macro series ingestion (rates, FX, CPI).
- `services/valuation_service.py`: derived value-investing metrics (PBR, PER, EV/EBITDA, dividend yield, quality flags).
- `services/csv_import_service.py`: controlled ingestion for manual fallback CSV files.

### Repositories (SQL read/write boundary)
- One repository per major domain table group; keeps SQL isolated from UI pages.

### Pages
- Each file in `app/pages/` maps to one dashboard page to keep MVP easy to navigate and extend.

### Data folders
- `data/raw/api/`: untouched extracts from stable APIs.
- `data/raw/manual/`: user-maintained CSVs when automation is fragile.
- `data/processed/`: cleaned and joined intermediate files (optional caches).
- `data/sqlite/dashboard.db`: single-file operational database for MVP.

### Scripts
- `init_db.py`: create/upgrade schema.
- `ingest_api_data.py`: pull data from API sources only.
- `ingest_manual_csv.py`: load manual files and validate schema.
- `recalculate_metrics.py`: recompute derived valuation/context metrics.

### SQL/docs/tests
- `sql/schema.sql`: canonical table/index definitions.
- `sql/seed.sql`: minimal seed values (market benchmarks, sample watchlist).
- `docs/data_dictionary.md`: clear field definitions and source lineage.
- `docs/operations_runbook.md`: how to refresh data daily/weekly.
- `tests/*`: sanity checks so updates don’t silently break screens.

---

## 3) Clear MVP scope

### In-scope (MVP)
1. **Market context dashboard** for Korean value investing decisions.
2. **Read-only analytics** (no order entry, no broker integration).
3. Core modules:
   - Market overview (index/sector valuation context)
   - Valuation screener (simple filters)
   - Company detail snapshot (valuation + financial trend)
   - Watchlist tracker (manual curation)
4. Daily/weekly refresh workflow with API-first + CSV fallback.
5. SQLite as the only database.

### Out-of-scope (MVP)
- Auto trading or signal execution.
- Real-time tick-by-tick feeds.
- High-frequency intraday analytics.
- Advanced portfolio optimizer.
- Complex alternative data crawling that is unstable legally/technically.

---

## 4) API data vs manual CSV fallback

Principle: **API where stable and repeatable; CSV fallback where automation is fragile or licensing-limited.**

### Prefer API in MVP
- **Daily price history** (KOSPI/KOSDAQ constituents in scope).
- **Benchmark index levels** (KOSPI, KOSDAQ, sector indices).
- **FX & rates** (KRW/USD, policy/base rates).
- **Basic company reference info** (ticker, name, sector).

### Manual CSV fallback in MVP (explicit)
- **Detailed fundamentals if API quality is inconsistent** (quarterly BS/IS/CF).
- **Consensus/estimate fields** (often unstable/paid/terms-restricted).
- **Shareholder structure / governance tags**.
- **One-off qualitative labels** (deep value candidate notes, moat flags, cyclicality tags).
- **Any source with scraping fragility** (site layout changes, anti-bot, legal ambiguity).

### Required manual CSV templates
- `manual_fundamentals.csv`
- `manual_governance_tags.csv`
- `manual_watchlist_notes.csv`

Each template should include `as_of_date`, `source_name`, and `updated_by` for auditability.

---

## 5) SQLite schema (MVP)

```sql
-- Master data
CREATE TABLE companies (
  company_id INTEGER PRIMARY KEY,
  ticker TEXT NOT NULL UNIQUE,
  company_name_kr TEXT NOT NULL,
  company_name_en TEXT,
  market_type TEXT,            -- KOSPI / KOSDAQ
  sector TEXT,
  industry TEXT,
  is_active INTEGER DEFAULT 1,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Daily prices
CREATE TABLE prices_daily (
  company_id INTEGER NOT NULL,
  trade_date TEXT NOT NULL,
  open_price REAL,
  high_price REAL,
  low_price REAL,
  close_price REAL,
  volume REAL,
  market_cap REAL,
  source_type TEXT NOT NULL,   -- api / manual
  source_name TEXT,
  PRIMARY KEY (company_id, trade_date),
  FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Financial statements (quarterly/yearly normalized)
CREATE TABLE fundamentals_periodic (
  company_id INTEGER NOT NULL,
  period_end TEXT NOT NULL,
  period_type TEXT NOT NULL,   -- Q / Y
  revenue REAL,
  operating_income REAL,
  net_income REAL,
  total_assets REAL,
  total_liabilities REAL,
  total_equity REAL,
  operating_cf REAL,
  investing_cf REAL,
  financing_cf REAL,
  shares_outstanding REAL,
  source_type TEXT NOT NULL,   -- api / manual
  source_name TEXT,
  PRIMARY KEY (company_id, period_end, period_type),
  FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Precomputed valuation/context metrics
CREATE TABLE valuation_metrics_daily (
  company_id INTEGER NOT NULL,
  metric_date TEXT NOT NULL,
  per REAL,
  pbr REAL,
  psr REAL,
  ev_ebitda REAL,
  dividend_yield REAL,
  roe REAL,
  debt_to_equity REAL,
  fcf_yield REAL,
  quality_flag TEXT,
  PRIMARY KEY (company_id, metric_date),
  FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Macro series
CREATE TABLE macro_series_daily (
  series_code TEXT NOT NULL,   -- KRWUSD, BOK_BASE_RATE, KOR_10Y, CPI
  metric_date TEXT NOT NULL,
  value REAL NOT NULL,
  unit TEXT,
  source_type TEXT NOT NULL,   -- api / manual
  source_name TEXT,
  PRIMARY KEY (series_code, metric_date)
);

-- Benchmarks and sector valuation context
CREATE TABLE benchmark_valuation_daily (
  benchmark_code TEXT NOT NULL, -- KOSPI, KOSDAQ, SECTOR_x
  metric_date TEXT NOT NULL,
  per REAL,
  pbr REAL,
  dividend_yield REAL,
  pb_percentile_5y REAL,
  per_percentile_5y REAL,
  source_type TEXT NOT NULL,
  source_name TEXT,
  PRIMARY KEY (benchmark_code, metric_date)
);

-- Watchlist and notes
CREATE TABLE watchlist_items (
  watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
  company_id INTEGER NOT NULL,
  added_date TEXT NOT NULL,
  thesis_summary TEXT,
  target_buy_zone TEXT,
  risk_notes TEXT,
  status TEXT DEFAULT 'active', -- active / archived
  conviction_score INTEGER,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Data quality / refresh tracking
CREATE TABLE data_refresh_log (
  refresh_id INTEGER PRIMARY KEY AUTOINCREMENT,
  dataset_name TEXT NOT NULL,
  refresh_time TEXT NOT NULL,
  status TEXT NOT NULL,          -- success / failed / partial
  row_count INTEGER,
  source_type TEXT,
  message TEXT
);

CREATE INDEX idx_prices_trade_date ON prices_daily(trade_date);
CREATE INDEX idx_fund_period_end ON fundamentals_periodic(period_end);
CREATE INDEX idx_metrics_date ON valuation_metrics_daily(metric_date);
```

---

## 6) App pages and page contents

### Page 1: Market Overview
Purpose: quick "is market cheap/expensive" context before stock-level work.

Contains:
- KOSPI/KOSDAQ valuation trend (PER, PBR, dividend yield).
- 5Y percentile bands for valuation.
- Macro snapshot: KRW/USD, base rate, 10Y yield, CPI trend.
- Sector heatmap (relative valuation vs own history).

### Page 2: Valuation Screener
Purpose: identify potential value candidates quickly.

Contains:
- Filters: market, sector, PBR range, PER range, ROE minimum, debt/equity cap, dividend yield minimum.
- Sort options: cheapest by PBR/PER, highest FCF yield, highest ROE within low PBR bucket.
- Table output with export-to-CSV.

### Page 3: Company Detail
Purpose: deepen conviction on one company.

Contains:
- Header snapshot: current valuation metrics + market cap + basic profile.
- 5Y trend charts: revenue, operating income, ROE, debt/equity.
- Historical valuation band chart (PBR/PER vs own history).
- Notes panel (manual thesis/governance/catalyst/risk).

### Page 4: Watchlist
Purpose: maintain a focused research queue.

Contains:
- Active watchlist table with conviction score and status.
- Thesis summary and risk notes.
- Last updated timestamp and stale-note warning.
- Manual add/update/archive workflow.

### Page 5: Data Health
Purpose: operational trust in the dashboard.

Contains:
- Last refresh time by dataset.
- Row counts and failed dataset alerts.
- Source-type breakdown (API vs manual).
- Missing data checks (e.g., stale fundamentals > 120 days).

---

## MVP operating policy (important)
- This product is a **decision-support dashboard**, not a trading platform.
- Keep ingestion jobs deterministic and low-maintenance.
- If automation becomes brittle, lock the field to manual CSV in MVP and document it.
