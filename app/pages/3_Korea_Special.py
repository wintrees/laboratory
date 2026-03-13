"""Korea Special page: local context indicators that are often manual fallback."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.config import load_settings
from app.ui.components import render_freshness_indicator, render_interpretation_box, render_page_intro
from app.ui.data_access import get_series_df

settings = load_settings()
db_path = Path(settings.sqlite_db_path)

render_page_intro(
    "Korea Special",
    "Use Korea-specific cycle/risk indicators as context filters before company-level analysis."
)
render_freshness_indicator(db_path)

spread_df = get_series_df(db_path, "CREDIT_SPREAD_PROXY", limit=180)
export_df = get_series_df(db_path, "EXPORT_CYCLE_PROXY", limit=180)

col1, col2 = st.columns(2)
with col1:
    st.subheader("Credit spread proxy")
    if spread_df.empty:
        st.warning("No credit spread proxy data.")
    else:
        st.line_chart(spread_df[["metric_date", "value"]].set_index("metric_date"))
with col2:
    st.subheader("Export cycle proxy")
    if export_df.empty:
        st.warning("No export cycle proxy data.")
    else:
        st.line_chart(export_df[["metric_date", "value"]].set_index("metric_date"))

render_interpretation_box(
    "Interpretation",
    "신용스프레드 확대는 위험회피 성향 강화로 해석할 수 있습니다. "
    "수출 사이클 개선은 한국 경기 민감 업종의 이익 기대를 지지할 수 있습니다."
)
