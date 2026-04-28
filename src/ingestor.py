"""
src/ingestor.py — Load and validate the input Excel file.
Computes all derived metrics needed by downstream modules.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import config


REQUIRED_COLUMNS = [
    "Platforms", "Date", "Total Sales", "Ads Spend", "Ads Sales",
    "ROAS", "Promo Spend", "Ads Sales %", "Ad Spend %",
    "Promo Spend %", "Turnover/Spends", "Impressions",
]


def load_and_enrich() -> pd.DataFrame:
    """
    Load the input Excel file, validate schema, compute derived columns.

    Returns
    -------
    pd.DataFrame
        Enriched DataFrame with all derived columns added.
    """
    path = Path(config.INPUT_FILE)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    df = pd.read_excel(path, sheet_name=config.INPUT_SHEET)

    # ── Apply column aliases (file-specific header normalization) ─────────────
    if hasattr(config, "COLUMN_ALIASES") and config.COLUMN_ALIASES:
        df = df.rename(columns=config.COLUMN_ALIASES)

    # ── Coerce numeric columns (Excel may store '-' or blanks in spend cells) ─
    NUMERIC_COLS = [
        "Total Sales", "Ads Spend", "Ads Sales", "Promo Spend",
        "ROAS", "Ads Sales %", "Ad Spend %", "Promo Spend %",
        "Turnover/Spends", "Impressions",
    ]
    for col in NUMERIC_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Spend columns default to 0 (not NaN) when missing — no spend is zero spend
    for spend_col in ["Ads Spend", "Promo Spend"]:
        if spend_col in df.columns:
            df[spend_col] = df[spend_col].fillna(0.0)


    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Input file is missing required columns: {missing}")

    # ── Standardise types ────────────────────────────────────────────────────
    df["Date"] = pd.to_datetime(df["Date"])
    df["Platforms"] = df["Platforms"].str.strip()

    # ── Sort ─────────────────────────────────────────────────────────────────
    df = df.sort_values(["Platforms", "Date"]).reset_index(drop=True)

    # ── Derived columns ──────────────────────────────────────────────────────
    # Total Spend (Ads + Promo) kept as an informational metric.
    df["Total Spend"]     = df["Ads Spend"] + df["Promo Spend"]

    # Active Spend = the column used for Efficiency Score and budget allocation.
    # Controlled by config.SPEND_METRIC (default: 'Ads Spend' only).
    spend_col = getattr(config, "SPEND_METRIC", "Total Spend")
    df["Active Spend"]    = df[spend_col].replace(0, np.nan)

    df["Efficiency Score"]    = df["Total Sales"] / df["Active Spend"]
    df["Halo Sales"]          = df["Total Sales"] - df["Ads Sales"]
    df["Halo Ratio"]          = df["Halo Sales"]  / df["Total Sales"].replace(0, np.nan)
    # Divergence: Efficiency Score vs raw ROAS (shows halo contribution)
    df["Efficiency vs ROAS Spread"] = df["Efficiency Score"] - df["ROAS"]

    # ── Data freshness flag ──────────────────────────────────────────────────
    analysis_date = df["Date"].max()
    platform_latest = df.groupby("Platforms")["Date"].max()
    cutoff = analysis_date - timedelta(days=config.DATA_FRESHNESS_WARNING_DAYS)
    df["Stale Data Flag"] = df["Platforms"].map(
        lambda p: platform_latest[p] < cutoff
    )

    return df


def get_platform_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return a quick summary DataFrame: one row per platform."""
    analysis_date = df["Date"].max()
    rows = []
    for platform, grp in df.groupby("Platforms"):
        latest = grp["Date"].max()
        rows.append({
            "Platform":            platform,
            "Total Rows":          len(grp),
            "First Date":          grp["Date"].min().date(),
            "Latest Date":         latest.date(),
            "Days Behind":         (analysis_date - latest).days,
            "Stale":               (analysis_date - latest).days > config.DATA_FRESHNESS_WARNING_DAYS,
            "Avg Total Sales":     grp["Total Sales"].mean(),
            "Avg Ads Spend":       grp["Ads Spend"].mean(),
            "Avg Promo Spend":     grp["Promo Spend"].mean(),
            "Avg Total Spend":     grp["Total Spend"].mean(),
            "Avg Active Spend":    grp["Active Spend"].mean(),
            "Avg Eff Score":       grp["Efficiency Score"].mean(),
            "Avg Halo Ratio":      grp["Halo Ratio"].mean(),
            "Spend Metric Used":   getattr(config, "SPEND_METRIC", "Total Spend"),
        })
    return pd.DataFrame(rows)
