"""
src/reporter.py — Excel (4 sheets) + plain-text executive summary output.
"""

import os
import textwrap
from datetime import datetime

import numpy as np
import pandas as pd
import config


# ─────────────────────────────────────────────────────────────────────────────
# Excel Report
# ─────────────────────────────────────────────────────────────────────────────

def write_excel(
    df_enriched: pd.DataFrame,
    channel_summary: pd.DataFrame,
    df_reallocation: pd.DataFrame,
    run_ts: str,
) -> str:
    """
    Write a 4-sheet Excel report.

    Returns the output file path.
    """
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    filename = f"Channel_Reallocation_{run_ts}.xlsx"
    filepath = os.path.join(config.OUTPUT_DIR, filename)

    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        _write_sheet1_raw(df_enriched, writer)
        _write_sheet2_summary(df_reallocation, writer)
        _write_sheet3_rolling(df_enriched, writer)
        _write_sheet4_reallocation(df_reallocation, writer)

    return filepath


def _write_sheet1_raw(df: pd.DataFrame, writer: pd.ExcelWriter):
    """Sheet 1: Full enriched data with all derived columns."""
    cols = [
        "Platforms", "Date", "Total Sales", "Ads Spend", "Ads Sales", "Promo Spend",
        "Total Spend", "ROAS", "Efficiency Score", "Halo Sales", "Halo Ratio",
        "Efficiency vs ROAS Spread", "Ads Sales %", "Impressions",
        "Rolling Window", "Rolling Eff Score", "Rolling Total Spend",
        "Eff Score Slope", "Spend Growth Rate", "Stale Data Flag",
    ]
    available = [c for c in cols if c in df.columns]
    out = df[available].copy()
    out["Date"] = out["Date"].dt.date
    out.to_excel(writer, sheet_name="1_Raw_Enriched", index=False)

    ws = writer.sheets["1_Raw_Enriched"]
    _autofit(ws)
    _apply_header_style(ws)


def _write_sheet2_summary(df: pd.DataFrame, writer: pd.ExcelWriter):
    """Sheet 2: One row per channel — current state + tier."""
    cols = [
        "Rank", "Platform", "Tier", "Saturation Status", "Is Halo Channel",
        "Avg Efficiency Score", "Avg ROAS", "Eff vs ROAS Spread",
        "Avg Halo Ratio", "Avg Ads Sales %",
        "Avg Total Sales (Rs)", "Avg Ads Spend (Rs)", "Avg Total Spend (Rs)", "Avg Impressions",
        "Latest Eff Slope", "Latest Spend Growth", "Window Used (days)",
        "Days Behind", "Stale Data Flag", "Status Reason", "Halo Note",
    ]
    available = [c for c in cols if c in df.columns]
    df[available].to_excel(writer, sheet_name="2_Channel_Summary", index=False)

    ws = writer.sheets["2_Channel_Summary"]
    _autofit(ws)
    _apply_header_style(ws)
    _colour_tier_rows(ws, df, available)


def _write_sheet3_rolling(df: pd.DataFrame, writer: pd.ExcelWriter):
    """Sheet 3: Pivoted rolling Efficiency Score per channel (date × channel)."""
    pivot = df.pivot_table(
        index="Date",
        columns="Platforms",
        values="Rolling Eff Score",
        aggfunc="first",
    )
    pivot.index = pivot.index.date
    pivot.index.name = "Date"
    pivot.reset_index().to_excel(writer, sheet_name="3_Rolling_Eff_Trend", index=False)

    ws = writer.sheets["3_Rolling_Eff_Trend"]
    _autofit(ws)
    _apply_header_style(ws)

    # Also add raw Efficiency Score pivot for reference
    pivot_raw = df.pivot_table(
        index="Date",
        columns="Platforms",
        values="Efficiency Score",
        aggfunc="first",
    )
    pivot_raw.index = pivot_raw.index.date
    pivot_raw.index.name = "Date"

    # Write to same sheet below, with a gap
    start_row = len(pivot) + 4
    pivot_raw.reset_index().to_excel(
        writer, sheet_name="3_Rolling_Eff_Trend", index=False, startrow=start_row
    )

    # Label the two sections
    ws.cell(row=1, column=1).value = "Rolling Efficiency Score (smoothed)"
    ws.cell(row=start_row + 1, column=1).value = "Daily Efficiency Score (raw)"


def _write_sheet4_reallocation(df: pd.DataFrame, writer: pd.ExcelWriter):
    """Sheet 4: Reallocation table — current spend, recommended spend, delta."""
    cols = [
        "Rank", "Platform", "Tier", "Saturation Status",
        "Current Avg Daily Ads Spend (Rs)", "Floor (Rs)",
        "Recommended Avg Daily Ads Spend (Rs)", "Delta (Rs)", "Delta %",
        "Projected Ads Sales (Rs)", "Projected Total Sales (Rs)", "Projected Halo Sales (Rs)", "Projected ROAS",
        "Revenue Opportunity", "Recommendation Narrative",
    ]
    available = [c for c in cols if c in df.columns]
    out = df[available].copy()
    if "Delta %" in out.columns:
        out["Delta %"] = out["Delta %"].apply(
            lambda x: f"{x:+.1%}" if not pd.isna(x) else ""
        )

    # Totals row
    tot_rec_spend = df["Recommended Avg Daily Ads Spend (Rs)"].sum()
    tot_proj_ads_sales = df["Projected Ads Sales (Rs)"].sum()
    
    totals = {
        "Platform": "TOTAL",
        "Current Avg Daily Ads Spend (Rs)": df["Current Avg Daily Ads Spend (Rs)"].sum(),
        "Recommended Avg Daily Ads Spend (Rs)": tot_rec_spend,
        "Delta (Rs)": df["Delta (Rs)"].sum(),
        "Projected Ads Sales (Rs)": tot_proj_ads_sales,
        "Projected Total Sales (Rs)": df["Projected Total Sales (Rs)"].sum(),
        "Projected Halo Sales (Rs)": df["Projected Halo Sales (Rs)"].sum(),
        "Projected ROAS": tot_proj_ads_sales / tot_rec_spend if tot_rec_spend > 0 else np.nan,
    }
    out = pd.concat([out, pd.DataFrame([totals])], ignore_index=True)

    out.to_excel(writer, sheet_name="4_Reallocation", index=False)

    ws = writer.sheets["4_Reallocation"]
    _autofit(ws)
    _apply_header_style(ws)
    _colour_tier_rows(ws, df, available)


# ─────────────────────────────────────────────────────────────────────────────
# Plain-Text Executive Summary
# ─────────────────────────────────────────────────────────────────────────────

def write_text_summary(
    df_reallocation: pd.DataFrame,
    run_ts: str,
    window_map: dict,
) -> str:
    """
    Write a human-readable executive summary .txt file.
    Returns the file path.
    """
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    filename = f"Reallocation_Summary_{run_ts}.txt"
    filepath = os.path.join(config.OUTPUT_DIR, filename)

    lines = []
    sep = "=" * 72

    lines.append(sep)
    lines.append("  CHANNEL REALLOCATION ENGINE — EXECUTIVE SUMMARY")
    lines.append(f"  Generated: {run_ts.replace('_', ' ')}")
    lines.append(f"  Analysis window: {config.REALLOCATION_LOOKBACK_DAYS}-day trailing average")
    lines.append(sep)

    # ── Portfolio overview ───────────────────────────────────────────────────
    total_spend_curr = df_reallocation["Current Avg Daily Ads Spend (Rs)"].sum()
    total_spend_rec  = df_reallocation["Recommended Avg Daily Ads Spend (Rs)"].sum()
    total_delta      = total_spend_rec - total_spend_curr
    portfolio_eff    = df_reallocation["Avg Efficiency Score"].mean()

    lines.append("")
    lines.append("PORTFOLIO OVERVIEW")
    lines.append("-" * 40)
    lines.append(f"  Channels analysed   : {len(df_reallocation)}")
    lines.append(f"  Current daily spend : ₹{total_spend_curr:,.0f}")
    lines.append(f"  Recommended spend   : ₹{total_spend_rec:,.0f}")
    lines.append(f"  Net budget change   : ₹{total_delta:+,.0f} ({total_delta/total_spend_curr:+.1%})")
    lines.append(f"  Portfolio avg eff.  : {portfolio_eff:.2f}x (Total Sales / Total Spend)")
    lines.append("")

    # Rolling windows used
    lines.append("ROLLING WINDOWS AUTO-SELECTED PER CHANNEL")
    lines.append("-" * 40)
    for p, w in window_map.items():
        lines.append(f"  {p:<15}: {w} days")
    lines.append("")

    # ── Per-channel detail ───────────────────────────────────────────────────
    tier_order = {"TOP": 0, "MID": 1, "BOTTOM": 2}
    sorted_df = df_reallocation.sort_values(
        "Tier", key=lambda col: col.map(lambda t: tier_order.get(t, 99))
    )

    lines.append(sep)
    lines.append("CHANNEL-BY-CHANNEL RECOMMENDATIONS")
    lines.append(sep)

    for _, row in sorted_df.iterrows():
        tier_badge = {"TOP": "[▲ TOP]", "MID": "[→ MID]", "BOTTOM": "[▼ BOT]"}.get(row["Tier"], "[?]")
        stale_note = "  ⚠️  STALE DATA" if row.get("Stale Data Flag") else ""
        halo_note  = "  🛡  HALO PROTECTED" if row.get("Is Halo Channel") else ""
        opp_note   = "  🚀 REVENUE OPPORTUNITY" if row.get("Revenue Opportunity") else ""

        lines.append("")
        lines.append(
            f"{tier_badge} {row['Platform']:<15}"
            f"  Eff: {row['Avg Efficiency Score']:.2f}x  |  ROAS: {row['Avg ROAS']:.2f}x  |  "
            f"Halo: {row['Avg Halo Ratio']:.1%}{stale_note}{halo_note}{opp_note}"
        )
        lines.append(
            f"  Status      : {row['Saturation Status']}"
        )
        lines.append(
            f"  Current     : Rs{row['Current Avg Daily Ads Spend (Rs)']:>10,.0f}/day"
        )
        delta_pct_val = row['Delta %']
        delta_pct_str = delta_pct_val if isinstance(delta_pct_val, str) else f"{delta_pct_val:+.1%}"
        lines.append(
            f"  Recommended : Rs{row['Recommended Avg Daily Ads Spend (Rs)']:>10,.0f}/day"
            f"  ({delta_pct_str})"
        )
        lines.append(
            f"  Floor       : Rs{row['Floor (Rs)']:>10,.0f}/day  (min Ads Spend to protect organic)"
        )
        # Wrap narrative
        narrative = row.get("Recommendation Narrative", "")
        for chunk in textwrap.wrap(narrative, width=68):
            lines.append(f"  → {chunk}")

    # ── Budget reconciliation ────────────────────────────────────────────────
    lines.append("")
    lines.append(sep)
    lines.append("BUDGET RECONCILIATION")
    lines.append("-" * 40)
    bottom_freed = df_reallocation[df_reallocation["Tier"] == "BOTTOM"]["Delta (Rs)"].sum()
    top_absorbed = df_reallocation[df_reallocation["Tier"] == "TOP"]["Delta (Rs)"].sum()
    residual     = top_absorbed + bottom_freed   # bottom delta is negative

    lines.append(f"  Budget freed from BOTTOM channels : ₹{abs(bottom_freed):,.0f}/day")
    lines.append(f"  Budget added to TOP channels      : ₹{top_absorbed:,.0f}/day")
    lines.append(
        f"  Residual (uncirculated)           : ₹{abs(residual):,.0f}/day"
        + (" (capped by MAX_INCREASE_PCT)" if abs(residual) > 1 else "")
    )
    lines.append("")
    
    # ── Projections ──────────────────────────────────────────────────────────
    lines.append(sep)
    lines.append("PROJECTED DAILY IMPACT (Based on Recommended Spend)")
    lines.append("-" * 40)
    tot_rec_spend = df_reallocation["Recommended Avg Daily Ads Spend (Rs)"].sum()
    tot_proj_ads_sales = df_reallocation["Projected Ads Sales (Rs)"].sum()
    tot_proj_total_sales = df_reallocation["Projected Total Sales (Rs)"].sum()
    tot_proj_halo = df_reallocation["Projected Halo Sales (Rs)"].sum()
    
    lines.append(f"  Recommended Ads Spend : ₹{tot_rec_spend:,.0f}/day")
    lines.append(f"  Projected Ads Sales   : ₹{tot_proj_ads_sales:,.0f}/day  (Projected ROAS: {tot_proj_ads_sales/tot_rec_spend if tot_rec_spend > 0 else 0:.2f}x)")
    lines.append(f"  Projected Halo Sales  : ₹{tot_proj_halo:,.0f}/day")
    lines.append(f"  Projected TOTAL Sales : ₹{tot_proj_total_sales:,.0f}/day (Eff: {tot_proj_total_sales/tot_rec_spend if tot_rec_spend > 0 else 0:.2f}x)")
    lines.append("")
    lines.append("  *Note: Projections assume linear scaling (historical Avg ROAS & Eff).")
    lines.append("   Realistically, marginal efficiency drops slightly as spend increases.")
    lines.append("")

    # ── Caveats ──────────────────────────────────────────────────────────────
    stale_channels = df_reallocation[df_reallocation.get("Stale Data Flag", False) == True]["Platform"].tolist() if "Stale Data Flag" in df_reallocation.columns else []
    if stale_channels:
        lines.append("CAVEATS")
        lines.append("-" * 40)
        lines.append(
            f"  Channels with stale data (>{config.DATA_FRESHNESS_WARNING_DAYS} days old): "
            + ", ".join(stale_channels)
        )
        lines.append(
            "  Recommendations for these channels are held at HOLD (no reallocation)."
        )
        lines.append(
            "  Refresh data before acting on any recommendation for these channels."
        )
        lines.append("")

    lines.append(sep)
    lines.append("  END OF REPORT")
    lines.append(sep)

    text = "\n".join(lines)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text)

    # Also print to console
    print(text)
    return filepath


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _autofit(ws):
    """Approximate column auto-fit for openpyxl."""
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                cell_len = len(str(cell.value)) if cell.value is not None else 0
                max_len = max(max_len, cell_len)
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)


def _apply_header_style(ws):
    """Bold + background colour for the header row."""
    from openpyxl.styles import PatternFill, Font, Alignment

    header_fill = PatternFill("solid", fgColor="1F3864")
    header_font = Font(bold=True, color="FFFFFF", size=10)

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"


def _colour_tier_rows(ws, df: pd.DataFrame, cols: list):
    """Colour-code rows by tier in the summary and reallocation sheets."""
    from openpyxl.styles import PatternFill

    TIER_COLOURS = {
        "TOP":    "C6EFCE",   # light green
        "MID":    "FFEB9C",   # light yellow
        "BOTTOM": "FFC7CE",   # light red
    }
    try:
        tier_col_idx = cols.index("Tier") + 1
    except ValueError:
        return

    for i, (_, row) in enumerate(df.iterrows(), start=2):
        tier = row.get("Tier", "")
        colour = TIER_COLOURS.get(tier)
        if colour:
            fill = PatternFill("solid", fgColor=colour)
            for cell in ws[i]:
                cell.fill = fill
