"""Valuation page: simple context-first valuation dashboard."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.config import load_settings
from app.ui.components import (
    render_freshness_indicator,
    render_interpretation_box,
    render_latest_metric_card,
    render_page_intro,
)
from app.ui.data_access import get_latest_point, get_series_df

settings = load_settings()
db_path = Path(settings.sqlite_db_path)

render_page_intro(
    "Valuation",
    "Focus on level + direction together: cheap market with improving risk context is different from cheap but deteriorating context."
)
render_freshness_indicator(db_path)

pbr = get_latest_point(db_path, "KOSPI_VALUATION_PBR")
spread = get_latest_point(db_path, "CREDIT_SPREAD_PROXY")

c1, c2 = st.columns(2)
with c1:
    render_latest_metric_card("Market Valuation (KOSPI PBR)", pbr, "x")
with c2:
    render_latest_metric_card("Credit Risk (Spread Proxy)", spread, "bps")

pbr_df = get_series_df(db_path, "KOSPI_VALUATION_PBR", limit=250)
spread_df = get_series_df(db_path, "CREDIT_SPREAD_PROXY", limit=250)

if not pbr_df.empty and not spread_df.empty:
    st.subheader("Context table (latest 10 points)")
    merged = pbr_df[["metric_date", "value"]].rename(columns={"value": "pbr"}).merge(
        spread_df[["metric_date", "value"]].rename(columns={"value": "credit_spread"}),
        on="metric_date",
        how="outer",
    ).sort_values("metric_date", ascending=False).head(10)
    st.dataframe(merged, use_container_width=True)

render_interpretation_box(
    "Interpretation",
    "낮은 PBR은 관심 후보를 넓혀주지만, 동시에 스프레드가 급등하면 변동성 구간일 수 있습니다. "
    "즉 밸류에이션과 위험지표를 함께 보세요."
)
