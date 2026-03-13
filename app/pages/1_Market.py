"""Market page: valuation context for Korean equities."""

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
    "Market",
    "Check valuation level first (cheap/expensive), then confirm short-term direction via recent change."
)
render_freshness_indicator(db_path)

pbr = get_latest_point(db_path, "KOSPI_VALUATION_PBR")
col1, col2 = st.columns(2)
with col1:
    render_latest_metric_card("KOSPI PBR", pbr, "x")
with col2:
    render_interpretation_box(
        "Quick interpretation",
        "PBR가 낮을수록 장기 가치투자 관점에서 부담이 낮을 수 있습니다. "
        "단, 업황/이익 사이클 확인이 필요합니다."
    )

st.subheader("KOSPI PBR trend")
df = get_series_df(db_path, "KOSPI_VALUATION_PBR", limit=120)
if df.empty:
    st.warning("KOSPI valuation data is missing. Please check manual CSV or config mapping.")
else:
    chart_df = df[["metric_date", "value"]].set_index("metric_date")
    st.line_chart(chart_df)
