"""
main.py — Channel Reallocation Engine orchestrator.

Usage:
    python main.py

Output:
    output/Channel_Reallocation_<timestamp>.xlsx
    output/Reallocation_Summary_<timestamp>.txt
"""

import sys
import io
# Force UTF-8 stdout so Unicode (rupee sign, arrows) prints correctly on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import os
from datetime import datetime

# Make sure project root is on the path when run from any cwd
sys.path.insert(0, os.path.dirname(__file__))

from src.ingestor    import load_and_enrich, get_platform_summary
from src.troas  import compute_rolling_metrics, get_platform_window_map
from src.saturation  import classify_channels
from src.reallocation import compute_reallocation
from src.reporter     import write_excel, write_text_summary
from src.html_reporter import save_html_report


def main():
    run_ts = datetime.now().strftime("%Y-%m-%d_%H-%M")
    print(f"\n{'='*60}")
    print(f"  Channel Reallocation Engine  |  {run_ts}")
    print(f"{'='*60}\n")

    # ── 1. Ingest & enrich ───────────────────────────────────────────────────
    print(">> Loading and enriching data...")
    df = load_and_enrich()

    summary = get_platform_summary(df)
    print("\nData Coverage:")
    print(summary[["Platform", "Total Rows", "First Date", "Latest Date", "Days Behind", "Stale"]].to_string(index=False))
    print()

    # ── 2. Rolling metrics ───────────────────────────────────────────────────
    print(">> Computing rolling TROAS and slopes...")
    df = compute_rolling_metrics(df)
    window_map = get_platform_window_map(df)

    print("\nAuto-selected rolling windows:")
    for p, w in window_map.items():
        print(f"  {p:<15}: {w} days")
    print()

    # ── 3. Saturation classification ─────────────────────────────────────────
    print(">> Classifying channels (Saturating / Stable / Headroom)...")
    channel_summary = classify_channels(df)

    print("\nChannel Status:")
    display_cols = [
        "Platform", "Saturation Status", "Is Halo Channel",
        "Avg TROAS", "Avg ROAS", "Avg Halo Ratio",
    ]
    print(channel_summary[display_cols].to_string(index=False))
    print()

    # ── 4. Reallocation ───────────────────────────────────────────────────────
    print(">> Computing tier assignments and budget reallocation...")
    df_realloc = compute_reallocation(channel_summary, df)

    print("\nTier Assignments:")
    disp = [
        "Platform", "Tier", "Saturation Status",
        "Delta %", "Revenue Opportunity",
    ]
    print(df_realloc[[c for c in disp if c in df_realloc.columns]].to_string(index=False))
    print()

    # ── 5. Output ─────────────────────────────────────────────────────────────
    print(">> Writing Excel report...")
    excel_path = write_excel(df, channel_summary, df_realloc, run_ts)
    print(f"   Excel saved: {excel_path}\n")

    print(">> Writing text executive summary...")
    txt_path = write_text_summary(df_realloc, run_ts, window_map)
    print(f"\n   Text saved: {txt_path}\n")

    print(">> Writing HTML report...")
    html_path = save_html_report(df, channel_summary, df_realloc, run_ts)
    print(f"   HTML saved: {html_path}\n")

    print(f"{'='*60}")
    print("  Done. Open the output folder for your reports.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
