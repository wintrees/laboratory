"""Macro page: FX and rates context."""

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
    "Macro",
    "View FX/rate trend as background risk conditions for valuation multiples."
)
render_freshness_indicator(db_path)

fx = get_latest_point(db_path, "KRWUSD")
base_rate = get_latest_point(db_path, "BOK_BASE_RATE")

col1, col2 = st.columns(2)
with col1:
    render_latest_metric_card("KRW/USD", fx)
with col2:
    render_latest_metric_card("BOK Base Rate", base_rate, "%")

render_interpretation_box(
    "Interpretation",
    "원화 약세(KRWUSD 상승)는 외국인 수급/리스크 프리미엄에 부담일 수 있습니다. "
    "금리 상승 국면은 밸류에이션 할인율에 영향을 줄 수 있습니다."
)

fx_df = get_series_df(db_path, "KRWUSD", limit=180)
if not fx_df.empty:
    st.subheader("KRW/USD trend")
    st.line_chart(fx_df[["metric_date", "value"]].set_index("metric_date"))

rate_df = get_series_df(db_path, "BOK_BASE_RATE", limit=180)
if not rate_df.empty:
    st.subheader("Base rate trend")
    st.line_chart(rate_df[["metric_date", "value"]].set_index("metric_date"))
