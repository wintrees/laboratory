"""Reusable Streamlit UI components."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.ui.data_access import LatestPoint, get_data_freshness


def render_page_intro(title: str, how_to_read: str) -> None:
    """Page header with short interpretation guidance."""
    st.title(title)
    st.info(f"How to read this page: {how_to_read}")


def render_interpretation_box(title: str, message: str) -> None:
    """Simple interpretation box with beginner-friendly text."""
    st.markdown(f"### {title}")
    st.write(message)


def render_latest_metric_card(label: str, point: LatestPoint, unit: str = "") -> None:
    """Render latest value and delta metric widget."""
    if point.latest_value is None:
        st.metric(label=label, value="N/A", delta=None)
        return

    delta = None
    if point.prev_value is not None:
        diff = point.latest_value - point.prev_value
        delta = f"{diff:+.2f}"

    value = f"{point.latest_value:.2f}"
    if unit:
        value = f"{value} {unit}"
    st.metric(label=label, value=value, delta=delta)


def render_freshness_indicator(db_path: Path) -> None:
    """Display latest data timestamp summary."""
    max_metric_date, max_fetched_at = get_data_freshness(db_path)
    st.caption(
        "Data freshness — "
        f"latest metric_date: {max_metric_date or 'N/A'} | "
        f"last fetch run: {max_fetched_at or 'N/A'}"
    )
