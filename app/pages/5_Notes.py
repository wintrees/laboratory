"""Notes page: context interpretation notes and data-health status."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.config import load_settings
from app.ui.components import render_freshness_indicator, render_page_intro
from app.ui.data_access import get_recent_fetch_logs

settings = load_settings()
db_path = Path(settings.sqlite_db_path)

render_page_intro(
    "Notes",
    "Use this page as your decision journal for context interpretation (not buy/sell orders)."
)
render_freshness_indicator(db_path)

st.subheader("How to use notes")
st.write(
    "- Market context insight\n"
    "- What changed this week\n"
    "- What to monitor next\n"
    "- What might invalidate current view"
)

st.subheader("Simple note template")
st.code(
    """
[Date]
- Regime: Risk On / Neutral / Risk Off
- Main drivers: (fx / spread / valuation)
- My interpretation:
- Next check:
- Invalidation condition:
""".strip()
)

st.subheader("Recent data fetch logs")
logs = get_recent_fetch_logs(db_path, limit=30)
if logs.empty:
    st.warning("No fetch logs found.")
else:
    st.dataframe(logs, use_container_width=True)
