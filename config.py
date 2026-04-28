"""
config.py — All tunable parameters for the Channel Reallocation Engine.
Edit values here; no other files need to change for parameter tuning.
"""

import os

# ─────────────────────────────────────────────
# I/O Paths
# ─────────────────────────────────────────────
INPUT_FILE = r"D:\2. Area\24 Mantra\April-26\Amazon_Reallocation_Daywise.xlsx"
INPUT_SHEET = "Sheet1"
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")

# Column name aliases: maps the file's actual column names -> canonical names used internally.
# If the file ever changes headers, update only this dict.
COLUMN_ALIASES = {
    "Sales":     "Total Sales",   # Amazon_Reallocation_Daywise uses 'Sales'
    "Ad Spend":  "Ads Spend",     # file uses 'Ad Spend' not 'Ads Spend'
}

# Which column is treated as "Spend" for Efficiency Score and budget allocation.
# Options: "Ads Spend" (ads budget only) or "Total Spend" (Ads + Promo combined).
SPEND_METRIC = "Ads Spend"   # User confirmed: only Ads Spend counts

# ─────────────────────────────────────────────
# Rolling Window — Auto-selection bounds
# ─────────────────────────────────────────────
# Window is auto-selected per channel based on Efficiency Score volatility (CV).
# High CV (volatile channel) → shorter window. Low CV (stable) → longer window.
WINDOW_MIN_DAYS = 7
WINDOW_MAX_DAYS = 30

# Manual override per channel (set to None to use auto-selection)
WINDOW_OVERRIDE: dict[str, int | None] = {
    "Amazon":     None,
    "BlinkIT":    None,
    "BigBasket":  None,
    "Swiggy":     None,
    "Zepto":      None,
}

# ─────────────────────────────────────────────
# Saturation Detection
# ─────────────────────────────────────────────
# Efficiency Score slope is classified using the portfolio-level MAD (median absolute deviation).
# Slopes beyond this multiple of MAD are flagged as significant.
SATURATION_MAD_MULTIPLIER = 0.5   # negative slope × MAD → Saturating
HEADROOM_MAD_MULTIPLIER   = 0.5   # positive slope × MAD → Headroom

# Minimum spend growth rate (fraction) over the window to confirm saturation.
# e.g. 0.05 = spend must be up ≥5% over window for "Saturating" flag to trigger.
SATURATION_SPEND_GROWTH_THRESHOLD = 0.05

# ─────────────────────────────────────────────
# Halo Channel Protection
# ─────────────────────────────────────────────
# A channel is flagged as a "Halo Channel" if its average Halo Ratio exceeds this.
# Halo channels are immune to Bottom-tier reduction regardless of Efficiency Score.
HALO_RATIO_THRESHOLD = 0.50   # 50% of Total Sales are organic/halo-driven

# ─────────────────────────────────────────────
# Budget & Reallocation
# ─────────────────────────────────────────────
# Set your fixed total daily budget here (in Rs).
# The engine will allocate this envelope across all channels.
# Set to None to use the current trailing average spend as the envelope.
TARGET_DAILY_BUDGET = 900_000   # Rs 9 lakh per day

# Trailing window (days) used to compute "current" spend baseline for comparison.
REALLOCATION_LOOKBACK_DAYS = 14

# Saturation status multipliers — applied on top of Efficiency Score
# when computing each channel's share of the budget envelope.
# Saturating channels get a lower weight even if halo-protected.
# Headroom channels get a boost.
STATUS_WEIGHT = {
    "HEADROOM":   1.30,
    "STABLE":     1.00,
    "SATURATING": 0.60,
    "STALE":      0.80,
}

# Maximum % of TARGET_DAILY_BUDGET any single channel can receive.
# Prevents one channel from absorbing everything if it dominates by efficiency.
MAX_CHANNEL_SHARE = 0.55   # no channel gets more than 55% of total budget

# Maximum % change from current spend in a single reallocation cycle.
# Prevents large single-step jumps that could destabilize operations.
MAX_CHANGE_PCT_PER_CYCLE = 0.35   # max 35% increase or decrease from current spend

# If a Top-tier channel's Efficiency Score exceeds this multiple of portfolio avg,
# flag it as a "Revenue Opportunity" — additional NEW budget would be well spent here.
REVENUE_OPPORTUNITY_MULTIPLIER = 1.40   # 40% better than portfolio avg → flag


# ─────────────────────────────────────────────
# Floor Protection (Data-Driven)
# ─────────────────────────────────────────────
# The floor for each channel is the HIGHER of:
#   (a) Minimum historical daily spend where Halo Sales > 0  (data-driven)
#   (b) FLOOR_HARD_MIN_PCT × trailing REALLOCATION_LOOKBACK_DAYS average spend (safety net)
FLOOR_HARD_MIN_PCT = 0.20   # 20% of trailing avg spend is the absolute minimum

# ─────────────────────────────────────────────
# Tier Thresholds (relative — percentile based on ranked Efficiency Scores)
# ─────────────────────────────────────────────
# Channels are ranked 1–N by trailing Efficiency Score. Then:
#   Top tier    = top TOP_TIER_PERCENTILE of channels
#   Bottom tier = bottom BOTTOM_TIER_PERCENTILE of channels
#   Mid tier    = everything in between
TOP_TIER_PERCENTILE    = 0.40   # top 40% → Top
BOTTOM_TIER_PERCENTILE = 0.40   # bottom 40% → Bottom
# With 5 channels: top 2 = Top, bottom 2 = Bottom, middle 1 = Mid

# ─────────────────────────────────────────────
# Data Quality
# ─────────────────────────────────────────────
# Channels whose most recent data is older than this many days are flagged
# with a data freshness warning and their recommendations carry lower confidence.
DATA_FRESHNESS_WARNING_DAYS = 30
