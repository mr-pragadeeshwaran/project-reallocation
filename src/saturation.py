"""
src/saturation.py — Saturation / Headroom detection per channel.

Uses the rolling Efficiency Score slope + spend growth rate computed by efficiency.py.
Classification:
    SATURATING  — slope significantly negative AND spend is growing
    STABLE      — slope roughly flat
    HEADROOM    — slope significantly positive
    STALE       — channel has outdated data (cannot assess)
"""

import pandas as pd
import numpy as np
import config


STATUS_SATURATING = "SATURATING"
STATUS_STABLE     = "STABLE"
STATUS_HEADROOM   = "HEADROOM"
STATUS_STALE      = "STALE"


def classify_channels(df: pd.DataFrame) -> pd.DataFrame:
    """
    Produce one summary row per channel with saturation status, halo flag,
    and trailing metrics for reallocation.

    Parameters
    ----------
    df : enriched DataFrame from efficiency.compute_rolling_metrics()

    Returns
    -------
    pd.DataFrame — one row per channel
    """
    # Compute the portfolio-level MAD of Eff Score Slope (all non-NaN values)
    all_slopes = df["Eff Score Slope"].dropna()
    slope_mad = _mad(all_slopes)

    lookback = config.REALLOCATION_LOOKBACK_DAYS
    analysis_date = df["Date"].max()

    rows = []
    for platform, grp in df.groupby("Platforms"):
        grp = grp.sort_values("Date")
        latest_date = grp["Date"].max()
        days_behind = (analysis_date - latest_date).days

        # Use trailing lookback window for current-state metrics
        trail = grp.tail(lookback)

        avg_eff_score     = trail["Efficiency Score"].mean()
        avg_total_sales   = trail["Total Sales"].mean()
        avg_active_spend  = trail["Active Spend"].mean()
        avg_total_spend   = trail["Total Spend"].mean()   # informational
        avg_halo_ratio    = trail["Halo Ratio"].mean()
        avg_ads_sales_pct = trail["Ads Sales %"].mean()
        avg_roas          = trail["ROAS"].mean()
        avg_impressions   = trail["Impressions"].mean()

        # Latest rolling slope and spend growth
        latest_slope        = grp["Eff Score Slope"].dropna().iloc[-1] if grp["Eff Score Slope"].dropna().shape[0] > 0 else np.nan
        latest_spend_growth = grp["Spend Growth Rate"].dropna().iloc[-1] if grp["Spend Growth Rate"].dropna().shape[0] > 0 else np.nan

        # ── Saturation classification ────────────────────────────────────────
        if days_behind > config.DATA_FRESHNESS_WARNING_DAYS:
            status = STATUS_STALE
            status_reason = f"Data is {days_behind} days old — no reliable current-state assessment"
        elif pd.isna(latest_slope):
            status = STATUS_STABLE
            status_reason = "Insufficient data for slope computation"
        else:
            neg_threshold = -slope_mad * config.SATURATION_MAD_MULTIPLIER
            pos_threshold =  slope_mad * config.HEADROOM_MAD_MULTIPLIER
            spend_growing = (
                not pd.isna(latest_spend_growth)
                and latest_spend_growth > config.SATURATION_SPEND_GROWTH_THRESHOLD
            )

            if latest_slope < neg_threshold and spend_growing:
                status = STATUS_SATURATING
                status_reason = (
                    f"Efficiency slope = {latest_slope:.4f} (below -{slope_mad * config.SATURATION_MAD_MULTIPLIER:.4f} MAD threshold) "
                    f"while spend is up {latest_spend_growth:.1%} — returns diminishing"
                )
            elif latest_slope < neg_threshold:
                # Slope negative but spend not growing → natural ebb, not saturation
                status = STATUS_STABLE
                status_reason = (
                    f"Efficiency slope declining ({latest_slope:.4f}) but spend is NOT growing "
                    f"— likely external/seasonal, not saturation"
                )
            elif latest_slope > pos_threshold:
                status = STATUS_HEADROOM
                status_reason = (
                    f"Efficiency slope = {latest_slope:.4f} (above +{slope_mad * config.HEADROOM_MAD_MULTIPLIER:.4f} MAD threshold) "
                    f"— efficiency improving, room to scale"
                )
            else:
                status = STATUS_STABLE
                status_reason = f"Efficiency slope = {latest_slope:.4f} — within normal variation band"

        # ── Halo channel flag ────────────────────────────────────────────────
        is_halo_channel = avg_halo_ratio >= config.HALO_RATIO_THRESHOLD
        halo_note = (
            f"HALO CHANNEL: {avg_halo_ratio:.1%} of sales are organic/halo-driven — protect even if ROAS looks weak"
            if is_halo_channel else ""
        )

        rows.append({
            "Platform":               platform,
            "Days Behind":            days_behind,
            "Saturation Status":      status,
            "Status Reason":          status_reason,
            "Is Halo Channel":        is_halo_channel,
            "Halo Note":              halo_note,
            "Avg Efficiency Score":   round(avg_eff_score, 2)   if not pd.isna(avg_eff_score) else np.nan,
            "Avg ROAS":               round(avg_roas, 2)         if not pd.isna(avg_roas) else np.nan,
            "Eff vs ROAS Spread":     round(avg_eff_score - avg_roas, 2) if not pd.isna(avg_eff_score) and not pd.isna(avg_roas) else np.nan,
            "Avg Total Sales (Rs)":   round(avg_total_sales)     if not pd.isna(avg_total_sales) else np.nan,
            "Avg Ads Spend (Rs)":     round(avg_active_spend)    if not pd.isna(avg_active_spend) else np.nan,
            "Avg Total Spend (Rs)":   round(avg_total_spend)     if not pd.isna(avg_total_spend) else np.nan,
            "Avg Halo Ratio":         round(avg_halo_ratio, 3)  if not pd.isna(avg_halo_ratio) else np.nan,
            "Avg Ads Sales %":        round(avg_ads_sales_pct, 3) if not pd.isna(avg_ads_sales_pct) else np.nan,
            "Avg Impressions":        round(avg_impressions)    if not pd.isna(avg_impressions) else np.nan,
            "Latest Eff Slope":       round(latest_slope, 5)    if not pd.isna(latest_slope) else np.nan,
            "Latest Spend Growth":    round(latest_spend_growth, 4) if not pd.isna(latest_spend_growth) else np.nan,
            "Window Used (days)":     int(grp["Rolling Window"].iloc[0]) if "Rolling Window" in grp.columns else np.nan,
            "Stale Data Flag":        days_behind > config.DATA_FRESHNESS_WARNING_DAYS,
        })

    summary = pd.DataFrame(rows)
    return summary


def _mad(series: pd.Series) -> float:
    """Median Absolute Deviation."""
    med = series.median()
    return (series - med).abs().median()
