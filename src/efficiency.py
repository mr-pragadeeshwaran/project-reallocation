"""
src/efficiency.py — Rolling Efficiency Score computation and window auto-selection.
"""

import pandas as pd
import numpy as np
import config


def auto_select_window(series: pd.Series) -> int:
    """
    Auto-select rolling window length based on Efficiency Score volatility.

    Logic:
        CV (coefficient of variation) = std / mean
        High CV  → volatile channel → shorter window (WINDOW_MIN_DAYS)
        Low CV   → stable channel  → longer window  (WINDOW_MAX_DAYS)
        Formula: window = MIN + (1 - clamp(CV, 0, 1)) * (MAX - MIN)
    """
    cv = series.std() / series.mean() if series.mean() != 0 else 1.0
    cv_clamped = min(cv, 1.0)
    window = int(
        config.WINDOW_MIN_DAYS
        + (1 - cv_clamped) * (config.WINDOW_MAX_DAYS - config.WINDOW_MIN_DAYS)
    )
    return max(config.WINDOW_MIN_DAYS, min(config.WINDOW_MAX_DAYS, window))


def compute_rolling_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each platform, compute rolling Efficiency Score, spend, and slopes.

    Adds columns (per-platform rolling):
        Rolling Window          — window length used for this platform
        Rolling Eff Score       — rolling mean Efficiency Score
        Rolling Total Spend     — rolling mean Total Spend
        Rolling Total Sales     — rolling mean Total Sales
        Rolling Impressions     — rolling mean Impressions
        Eff Score Slope         — linear slope of Efficiency Score over window
        Spend Slope             — linear slope of Total Spend over window
        Spend Growth Rate       — (last - first) / first over window
    """
    result_parts = []

    for platform, grp in df.groupby("Platforms"):
        grp = grp.copy().sort_values("Date").reset_index(drop=True)

        # Determine window
        override = config.WINDOW_OVERRIDE.get(platform)
        if override is not None:
            window = int(override)
        else:
            window = auto_select_window(grp["Efficiency Score"].dropna())

        grp["Rolling Window"] = window

        # Rolling means
        for col, alias in [
            ("Efficiency Score", "Rolling Eff Score"),
            ("Active Spend",     "Rolling Active Spend"),
            ("Total Sales",      "Rolling Total Sales"),
            ("Impressions",      "Rolling Impressions"),
        ]:
            grp[alias] = grp[col].rolling(window, min_periods=max(3, window // 2)).mean()

        # Rolling slope of Efficiency Score (linear regression over window)
        eff_slopes = _rolling_slope(grp["Efficiency Score"], window)
        grp["Eff Score Slope"] = eff_slopes

        # Rolling slope of Active Spend
        spend_slopes = _rolling_slope(grp["Active Spend"].fillna(0), window)
        grp["Spend Slope"] = spend_slopes

        # Spend growth rate over the window
        grp["Spend Growth Rate"] = (
            grp["Active Spend"]
            .pct_change(periods=window - 1)
        )

        result_parts.append(grp)

    return pd.concat(result_parts, ignore_index=True).sort_values(
        ["Platforms", "Date"]
    ).reset_index(drop=True)


def _rolling_slope(series: pd.Series, window: int) -> pd.Series:
    """
    Compute a rolling linear slope (dy/dx) using a fixed window.
    Returns NaN where there are insufficient points.
    """
    slopes = [np.nan] * len(series)
    arr = series.values
    min_pts = max(3, window // 2)

    for i in range(len(arr)):
        start = max(0, i - window + 1)
        segment = arr[start : i + 1]
        # Drop NaNs within segment
        valid_mask = ~np.isnan(segment)
        if valid_mask.sum() < min_pts:
            continue
        x = np.arange(len(segment))[valid_mask].astype(float)
        y = segment[valid_mask]
        # Slope via closed-form least squares
        n = len(x)
        slope = (n * np.dot(x, y) - x.sum() * y.sum()) / (
            n * np.dot(x, x) - x.sum() ** 2 + 1e-12
        )
        slopes[i] = slope

    return pd.Series(slopes, index=series.index)


def get_platform_window_map(df: pd.DataFrame) -> dict[str, int]:
    """Return {platform: window_days} actually used."""
    return (
        df.groupby("Platforms")["Rolling Window"]
        .first()
        .dropna()
        .astype(int)
        .to_dict()
    )
