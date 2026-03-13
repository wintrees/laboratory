"""Streamlit entry page: Home."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.config import load_settings
from app.ui.components import render_freshness_indicator, render_interpretation_box, render_page_intro
from app.ui.data_access import get_all_series_latest
from app.ui.regime import compute_regime

st.set_page_config(page_title="Korean Value Context Dashboard", page_icon="📊", layout="wide")

settings = load_settings()
db_path = Path(settings.sqlite_db_path)

render_page_intro(
    "Home — Korean Value Context Dashboard",
    "Start from regime + freshness, then drill into Market/Macro/Korea Special/Valuation/Notes."
)
render_freshness_indicator(db_path)

regime_label, regime_score, details = compute_regime(db_path)

col1, col2 = st.columns([1, 1])
with col1:
    st.subheader("Regime Summary (context only)")
    st.metric("Current Regime", regime_label, delta=f"score={regime_score:+.2f}")
    st.caption(
        f"fx={details['fx_score']:+.1f}, spread={details['spread_score']:+.1f}, "
        f"valuation={details['valuation_score']:+.1f}"
    )
with col2:
    render_interpretation_box(
        "Interpretation",
        "이 카드는 매수/매도 신호가 아닙니다. 시장 위험선호의 방향성(Risk On/Neutral/Risk Off)을 "
        "간단히 확인하고, 다음 페이지에서 근거 지표를 검토하세요."
    )

st.divider()
st.subheader("Latest Indicator Snapshot")
latest_df = get_all_series_latest(db_path)
if latest_df.empty:
    st.warning("No data found in SQLite yet. Run: python scripts/update_data.py")
else:
    st.dataframe(latest_df, use_container_width=True)
