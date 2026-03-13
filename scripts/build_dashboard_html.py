"""Build a static HTML dashboard from SQLite data.

Usage:
    python scripts/build_dashboard_html.py

Output:
    dist/dashboard.html
"""

from __future__ import annotations

import html
import sqlite3
from pathlib import Path

DB_PATH = Path("data/sqlite/dashboard.db")
OUT_PATH = Path("dist/dashboard.html")


def _query(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[tuple]:
    return conn.execute(sql, params).fetchall()


def _latest_point(conn: sqlite3.Connection, code: str) -> tuple[str | None, float | None, float | None]:
    rows = _query(
        conn,
        """
        SELECT metric_date, value
        FROM macro_series_daily
        WHERE series_code = ?
        ORDER BY metric_date DESC
        LIMIT 2
        """,
        (code,),
    )
    if not rows:
        return None, None, None
    latest_date, latest_val = rows[0]
    prev_val = rows[1][1] if len(rows) > 1 else None
    return str(latest_date), float(latest_val), float(prev_val) if prev_val is not None else None


def _series_rows(conn: sqlite3.Connection, code: str, limit: int = 12) -> list[tuple[str, float]]:
    rows = _query(
        conn,
        """
        SELECT metric_date, value
        FROM macro_series_daily
        WHERE series_code = ?
        ORDER BY metric_date DESC
        LIMIT ?
        """,
        (code, limit),
    )
    rows.reverse()
    return [(str(d), float(v)) for d, v in rows]


def _freshness(conn: sqlite3.Connection) -> tuple[str, str]:
    metric_date = _query(conn, "SELECT COALESCE(MAX(metric_date), 'N/A') FROM macro_series_daily")[0][0]
    fetched_at = _query(conn, "SELECT COALESCE(MAX(fetched_at), 'N/A') FROM data_fetch_log")[0][0]
    return str(metric_date), str(fetched_at)


def _regime(conn: sqlite3.Connection) -> tuple[str, float]:
    _, fx_latest, fx_prev = _latest_point(conn, "KRWUSD")
    _, spread_latest, spread_prev = _latest_point(conn, "CREDIT_SPREAD_PROXY")
    _, pbr_latest, _ = _latest_point(conn, "KOSPI_VALUATION_PBR")

    fx_score = 0.0
    if fx_latest is not None and fx_prev is not None:
        d = fx_latest - fx_prev
        fx_score = -1.0 if d > 15 else (1.0 if d < -15 else 0.0)

    spread_score = 0.0
    if spread_latest is not None and spread_prev is not None:
        d = spread_latest - spread_prev
        spread_score = -1.0 if d > 10 else (1.0 if d < -10 else 0.0)

    valuation_score = 0.0
    if pbr_latest is not None:
        valuation_score = 1.0 if pbr_latest < 0.95 else (-1.0 if pbr_latest > 1.2 else 0.0)

    weighted = 0.4 * fx_score + 0.4 * spread_score + 0.2 * valuation_score
    if weighted >= 0.25:
        return "Risk On", weighted
    if weighted <= -0.25:
        return "Risk Off", weighted
    return "Neutral", weighted


def _kpi_card(name: str, latest: float | None, prev: float | None, unit: str = "") -> str:
    if latest is None:
        return f"<div class='card'><h3>{html.escape(name)}</h3><p class='val'>N/A</p></div>"
    delta = "N/A" if prev is None else f"{latest - prev:+.2f}"
    return (
        f"<div class='card'><h3>{html.escape(name)}</h3>"
        f"<p class='val'>{latest:.2f} {html.escape(unit)}</p>"
        f"<p class='delta'>Δ {delta}</p></div>"
    )


def _simple_table(title: str, rows: list[tuple[str, float]]) -> str:
    body = "".join(f"<tr><td>{html.escape(d)}</td><td>{v:.2f}</td></tr>" for d, v in rows)
    return (
        f"<section><h3>{html.escape(title)}</h3>"
        "<table><thead><tr><th>Date</th><th>Value</th></tr></thead>"
        f"<tbody>{body}</tbody></table></section>"
    )


def build_html() -> str:
    if not DB_PATH.exists():
        return """<html><body><h1>Dashboard data not found</h1><p>Run: python scripts/update_data.py first.</p></body></html>"""

    with sqlite3.connect(DB_PATH) as conn:
        latest_metric_date, last_fetch = _freshness(conn)
        regime_label, regime_score = _regime(conn)

        _, pbr_latest, pbr_prev = _latest_point(conn, "KOSPI_VALUATION_PBR")
        _, fx_latest, fx_prev = _latest_point(conn, "KRWUSD")
        _, spread_latest, spread_prev = _latest_point(conn, "CREDIT_SPREAD_PROXY")
        _, export_latest, export_prev = _latest_point(conn, "EXPORT_CYCLE_PROXY")

        pbr_rows = _series_rows(conn, "KOSPI_VALUATION_PBR")
        fx_rows = _series_rows(conn, "KRWUSD")
        spread_rows = _series_rows(conn, "CREDIT_SPREAD_PROXY")
        export_rows = _series_rows(conn, "EXPORT_CYCLE_PROXY")

    return f"""
<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Korean Value Dashboard (HTML Snapshot)</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; background: #f7f7f9; color: #222; }}
    .top {{ display:flex; gap:16px; flex-wrap:wrap; }}
    .card {{ background:white; border:1px solid #ddd; border-radius:10px; padding:14px; min-width:180px; }}
    .val {{ font-size: 24px; margin: 8px 0 4px 0; }}
    .delta {{ color:#666; margin:0; }}
    .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap:16px; margin-top:16px; }}
    section {{ background:white; border:1px solid #ddd; border-radius:10px; padding:12px; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th, td {{ border-bottom:1px solid #eee; text-align:left; padding:6px; }}
    .note {{ background:#eef6ff; border:1px solid #cfe3ff; border-radius:8px; padding:10px; margin:10px 0; }}
    small {{ color:#666; }}
  </style>
</head>
<body>
  <h1>📊 Korean Value Context Dashboard (HTML)</h1>
  <p><small>Freshness: metric_date={html.escape(latest_metric_date)} | last_fetch={html.escape(last_fetch)}</small></p>

  <div class="note">
    <b>How to read:</b> 이 화면은 매수/매도 신호가 아니라 시장 맥락 확인용입니다.
    먼저 Regime → Macro/Spread → Valuation 순서로 읽어보세요.
  </div>

  <div class="top">
    <div class='card'><h3>Regime Summary</h3><p class='val'>{html.escape(regime_label)}</p><p class='delta'>score {regime_score:+.2f}</p></div>
    {_kpi_card('KOSPI PBR', pbr_latest, pbr_prev, 'x')}
    {_kpi_card('KRW/USD', fx_latest, fx_prev, '')}
    {_kpi_card('Credit Spread Proxy', spread_latest, spread_prev, 'bps')}
    {_kpi_card('Export Cycle Proxy', export_latest, export_prev, 'idx')}
  </div>

  <div class="grid">
    {_simple_table('Market: KOSPI PBR (최근 12개)', pbr_rows)}
    {_simple_table('Macro: KRW/USD (최근 12개)', fx_rows)}
    {_simple_table('Korea Special: Credit Spread (최근 12개)', spread_rows)}
    {_simple_table('Korea Special: Export Cycle (최근 12개)', export_rows)}
  </div>

  <p><small>Tip: 최신 데이터 반영하려면 <code>python scripts/update_data.py</code> 후 <code>python scripts/build_dashboard_html.py</code>를 다시 실행하세요.</small></p>
</body>
</html>
"""


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    content = build_html()
    OUT_PATH.write_text(content, encoding="utf-8")
    print(f"Generated: {OUT_PATH}")


if __name__ == "__main__":
    main()
