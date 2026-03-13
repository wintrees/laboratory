"""Simple market regime scoring (context only, not trading signal)."""

from __future__ import annotations

from pathlib import Path

from app.ui.data_access import get_series_df


def _delta_over_n(df, n: int) -> float | None:
    if df.empty or len(df) <= n:
        return None
    latest = float(df.iloc[-1]["value"])
    base = float(df.iloc[-(n + 1)]["value"])
    return latest - base


def compute_regime(db_path: Path) -> tuple[str, float, dict[str, float]]:
    """Compute simple weighted regime label.

    Inputs:
    - KRWUSD 5-step change (KRW weakness -> risk-off)
    - CREDIT_SPREAD_PROXY 5-step change (wider spread -> risk-off)
    - KOSPI_VALUATION_PBR latest level (very cheap -> risk-on)
    """
    fx_df = get_series_df(db_path, "KRWUSD", limit=30)
    spread_df = get_series_df(db_path, "CREDIT_SPREAD_PROXY", limit=30)
    pbr_df = get_series_df(db_path, "KOSPI_VALUATION_PBR", limit=30)

    fx_delta = _delta_over_n(fx_df, 5)
    spread_delta = _delta_over_n(spread_df, 5)

    if fx_delta is None:
        fx_score = 0.0
    elif fx_delta > 15:
        fx_score = -1.0
    elif fx_delta < -15:
        fx_score = 1.0
    else:
        fx_score = 0.0

    if spread_delta is None:
        spread_score = 0.0
    elif spread_delta > 10:
        spread_score = -1.0
    elif spread_delta < -10:
        spread_score = 1.0
    else:
        spread_score = 0.0

    if pbr_df.empty:
        valuation_score = 0.0
    else:
        latest_pbr = float(pbr_df.iloc[-1]["value"])
        if latest_pbr < 0.95:
            valuation_score = 1.0
        elif latest_pbr > 1.2:
            valuation_score = -1.0
        else:
            valuation_score = 0.0

    weighted = 0.4 * fx_score + 0.4 * spread_score + 0.2 * valuation_score

    if weighted >= 0.25:
        label = "Risk On"
    elif weighted <= -0.25:
        label = "Risk Off"
    else:
        label = "Neutral"

    details = {
        "fx_score": fx_score,
        "spread_score": spread_score,
        "valuation_score": valuation_score,
    }
    return label, weighted, details
