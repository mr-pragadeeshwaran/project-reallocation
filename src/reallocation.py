"""
src/reallocation.py — Channel tier ranking and budget reallocation logic.

Core approach:
    1. Target a fixed daily budget envelope (config.TARGET_DAILY_BUDGET or trailing avg).
    2. Reserve each channel's floor first (data-driven minimum spend to protect organic value).
    3. Distribute remaining budget proportionally using:
           weight = Efficiency Score × Saturation Multiplier
       Headroom channels get a boost, Saturating channels get penalised.
    4. Apply a per-channel max-change guard (MAX_CHANGE_PCT_PER_CYCLE) so no channel
       jumps wildly in a single reallocation cycle.
    5. Ensure no channel exceeds MAX_CHANNEL_SHARE of the total envelope.

This always produces real reallocation even when all channels are halo-protected,
because the logic is about optimal distribution — not just freeing bottom-tier budget.
"""

import numpy as np
import pandas as pd
import config
from src.saturation import STATUS_SATURATING, STATUS_HEADROOM, STATUS_STABLE, STATUS_STALE

TIER_TOP    = "TOP"
TIER_MID    = "MID"
TIER_BOTTOM = "BOTTOM"


# ─────────────────────────────────────────────────────────────────────────────
# Floor Computation
# ─────────────────────────────────────────────────────────────────────────────

def compute_floors(df_raw: pd.DataFrame, current_spend: dict[str, float]) -> dict[str, float]:
    """
    Compute a data-driven spend floor per channel.

    Floor = max of:
        (a) Minimum historical daily Active Spend on days where Halo Sales > 0
        (b) FLOOR_HARD_MIN_PCT x trailing avg Active Spend
    """
    floors = {}
    for platform, grp in df_raw.groupby("Platforms"):
        hard_floor = config.FLOOR_HARD_MIN_PCT * current_spend[platform]

        # Data-driven: min Ads Spend on days where the channel still generated halo uplift
        halo_positive = grp[grp["Halo Sales"] > 0]["Active Spend"].dropna()
        data_floor = halo_positive.min() if len(halo_positive) > 0 else 0.0

        floors[platform] = max(hard_floor, data_floor)
    return floors


# ─────────────────────────────────────────────────────────────────────────────
# Tier Assignment
# ─────────────────────────────────────────────────────────────────────────────

def assign_tiers(channel_summary: pd.DataFrame) -> pd.DataFrame:
    """
    Assign TOP / MID / BOTTOM based on Efficiency Score rank.
    Saturation status is captured separately as a weight multiplier — it does NOT
    block reallocation, it just biases the distribution.
    """
    df = channel_summary.copy()
    n = len(df)

    df = df.sort_values("Avg Efficiency Score", ascending=False).reset_index(drop=True)
    df["Rank"] = df.index + 1

    n_top    = max(1, round(n * config.TOP_TIER_PERCENTILE))
    n_bottom = max(1, round(n * config.BOTTOM_TIER_PERCENTILE))

    def base_tier(row):
        if row["Saturation Status"] == STATUS_STALE:
            return TIER_MID
        if row["Rank"] <= n_top:
            return TIER_TOP
        if row["Rank"] > (n - n_bottom):
            return TIER_BOTTOM
        return TIER_MID

    df["Tier"] = df.apply(base_tier, axis=1)

    # Saturating BOTTOM → stays BOTTOM (not halo-overridden — just gets a lower floor, not zero)
    # Saturating MID → stays MID (halo channels stay at MID, not demoted further)
    sat_and_not_halo = (df["Saturation Status"] == STATUS_SATURATING) & ~df["Is Halo Channel"]
    df.loc[sat_and_not_halo & (df["Tier"] != TIER_TOP), "Tier"] = TIER_BOTTOM

    # Headroom in MID → upgrade to TOP if above median
    median_eff = df["Avg Efficiency Score"].median()
    df.loc[
        (df["Saturation Status"] == STATUS_HEADROOM)
        & (df["Tier"] == TIER_MID)
        & (df["Avg Efficiency Score"] >= median_eff),
        "Tier"
    ] = TIER_TOP

    return df


# ─────────────────────────────────────────────────────────────────────────────
# Core Reallocation: Envelope Distribution
# ─────────────────────────────────────────────────────────────────────────────

def compute_reallocation(
    channel_summary: pd.DataFrame,
    df_raw: pd.DataFrame,
) -> pd.DataFrame:
    """
    Allocate the fixed budget envelope across all channels and compute deltas.
    """
    lookback = config.REALLOCATION_LOOKBACK_DAYS

    # Current spend = trailing lookback avg of Active Spend (Ads Spend only) per channel
    current_spend = {}
    for platform, grp in df_raw.groupby("Platforms"):
        current_spend[platform] = grp.tail(lookback)["Active Spend"].mean()

    # Target budget envelope
    if config.TARGET_DAILY_BUDGET is not None:
        target_total = float(config.TARGET_DAILY_BUDGET)
    else:
        target_total = sum(current_spend.values())

    floors = compute_floors(df_raw, current_spend)
    df = assign_tiers(channel_summary)

    df["Current Avg Daily Ads Spend (Rs)"] = df["Platform"].map(current_spend)
    df["Floor (Rs)"]                        = df["Platform"].map(floors)

    # ── Validate floors don't exceed target budget ───────────────────────────
    total_floors = sum(floors.values())
    if total_floors > target_total:
        # Scale floors down proportionally if they exceed budget
        scale = target_total / total_floors
        floors = {p: v * scale for p, v in floors.items()}
        df["Floor (Rs)"] = df["Platform"].map(floors)
        total_floors = target_total

    # ── Compute allocation weights ───────────────────────────────────────────
    # weight = Efficiency Score × Saturation Multiplier
    status_weights = config.STATUS_WEIGHT
    df["Saturation Multiplier"] = df["Saturation Status"].map(
        lambda s: status_weights.get(s, 1.0)
    )
    df["Allocation Weight"] = df["Avg Efficiency Score"] * df["Saturation Multiplier"]

    # ── Distribute remaining budget after floors ─────────────────────────────
    remaining = target_total - total_floors
    total_weight = df["Allocation Weight"].sum()

    raw_alloc = {}
    for _, row in df.iterrows():
        p = row["Platform"]
        share = row["Allocation Weight"] / total_weight
        raw_alloc[p] = floors[p] + (remaining * share)

    # ── Apply channel cap (MAX_CHANNEL_SHARE) ────────────────────────────────
    raw_alloc = _apply_channel_cap(raw_alloc, target_total, floors, df)

    # ── Apply per-cycle change guard (MAX_CHANGE_PCT_PER_CYCLE) ─────────────
    capped_alloc = {}
    for p, rec in raw_alloc.items():
        curr = current_spend[p]
        max_up   = curr * (1 + config.MAX_CHANGE_PCT_PER_CYCLE)
        max_down = max(curr * (1 - config.MAX_CHANGE_PCT_PER_CYCLE), floors[p])
        capped_alloc[p] = max(max_down, min(max_up, rec))

    # Rescale capped allocations to exactly hit the target total
    capped_total = sum(capped_alloc.values())
    if capped_total > 0:
        scale = target_total / capped_total
        final_alloc = {p: v * scale for p, v in capped_alloc.items()}
    else:
        final_alloc = capped_alloc

    df["Recommended Avg Daily Ads Spend (Rs)"] = df["Platform"].map(final_alloc)
    df["Delta (Rs)"] = df["Recommended Avg Daily Ads Spend (Rs)"] - df["Current Avg Daily Ads Spend (Rs)"]
    df["Delta %"]    = df["Delta (Rs)"] / df["Current Avg Daily Ads Spend (Rs)"]

    # ── Compute Projections ──────────────────────────────────────────────────
    # Note: This assumes linear scaling (first-order projection). Realistically,
    # as spend increases, marginal efficiency drops slightly.
    df["Projected Total Sales (Rs)"] = df["Recommended Avg Daily Ads Spend (Rs)"] * df["Avg Efficiency Score"]
    df["Projected Ads Sales (Rs)"]   = df["Recommended Avg Daily Ads Spend (Rs)"] * df["Avg ROAS"]
    df["Projected Halo Sales (Rs)"]  = df["Projected Total Sales (Rs)"] - df["Projected Ads Sales (Rs)"]
    # Projected ROAS is the same as Avg ROAS if we assume linear scaling, but we'll include it for clarity
    df["Projected ROAS"]             = df["Avg ROAS"]

    # ── Revenue Opportunity flag ─────────────────────────────────────────────
    portfolio_avg_eff = df["Avg Efficiency Score"].mean()
    threshold = portfolio_avg_eff * config.REVENUE_OPPORTUNITY_MULTIPLIER
    df["Revenue Opportunity"] = df.apply(
        lambda row: (
            row["Tier"] == TIER_TOP
            and row["Avg Efficiency Score"] >= threshold
            and row["Saturation Status"] not in (STATUS_STALE, STATUS_SATURATING)
        ),
        axis=1,
    )

    # ── Recommendation Narrative ─────────────────────────────────────────────
    df["Recommendation Narrative"] = df.apply(
        _build_narrative,
        axis=1,
        args=(portfolio_avg_eff, threshold, target_total),
    )

    # Re-sort by rank
    df = df.sort_values("Rank").reset_index(drop=True)
    return df


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _apply_channel_cap(
    alloc: dict,
    target_total: float,
    floors: dict,
    df: pd.DataFrame,
) -> dict:
    """
    Iteratively cap any channel that exceeds MAX_CHANNEL_SHARE × target_total
    and redistribute the excess to uncapped channels proportionally.
    """
    max_per_channel = target_total * config.MAX_CHANNEL_SHARE
    alloc = alloc.copy()
    weights = dict(zip(df["Platform"], df["Allocation Weight"]))

    for _ in range(10):   # iterate until stable
        capped = {p: v for p, v in alloc.items() if v > max_per_channel}
        if not capped:
            break
        excess = sum(v - max_per_channel for v in capped.values())
        for p in capped:
            alloc[p] = max_per_channel

        uncapped = {p: v for p, v in alloc.items() if v < max_per_channel}
        if not uncapped:
            break
        total_uncapped_weight = sum(weights[p] for p in uncapped)
        for p in uncapped:
            share = weights[p] / total_uncapped_weight
            alloc[p] = min(alloc[p] + excess * share, max_per_channel)

    return alloc


def _build_narrative(
    row: pd.Series,
    portfolio_avg_eff: float,
    opp_threshold: float,
    target_total: float,
) -> str:
    platform  = row["Platform"]
    tier      = row["Tier"]
    status    = row["Saturation Status"]
    eff       = row["Avg Efficiency Score"]
    delta_pct = row["Delta %"]
    delta_rs  = row["Delta (Rs)"]
    floor_val = row["Floor (Rs)"]
    is_halo   = row["Is Halo Channel"]
    is_opp    = row["Revenue Opportunity"]
    sat_mult  = row["Saturation Multiplier"]

    parts = []

    if status == STATUS_STALE:
        parts.append(
            f"WARNING: {platform} data is {row['Days Behind']} days old. "
            f"Allocation is provisional \u2014 refresh data before acting."
        )
        return " ".join(parts)

    direction = "INCREASE" if delta_rs > 500 else ("REDUCE" if delta_rs < -500 else "HOLD")
    tier_label = {"TOP": "INCREASE", "MID": "HOLD", "BOTTOM": "REDUCE"}.get(tier, "HOLD")

    parts.append(
        f"[{direction}] {platform}: "
        f"Eff Score {eff:.2f}x (portfolio avg {portfolio_avg_eff:.2f}x), "
        f"Saturation = {status} (weight multiplier {sat_mult:.2f}x)."
    )

    if abs(delta_rs) > 500:
        sign = "+" if delta_rs > 0 else "-"
        parts.append(
            f"Ads Spend: Rs{row['Current Avg Daily Ads Spend (Rs)']:,.0f} "
            f"-> Rs{row['Recommended Avg Daily Ads Spend (Rs)']:,.0f}/day "
            f"({sign}Rs{abs(delta_rs):,.0f}, {delta_pct:+.1%})."
        )
    else:
        parts.append("No meaningful change required \u2014 hold current spend.")

    if is_halo:
        parts.append(
            f"HALO CHANNEL (Halo Ratio {row['Avg Halo Ratio']:.1%}): "
            f"Floor is Rs{floor_val:,.0f}/day to protect organic contribution."
        )

    if status == STATUS_SATURATING:
        parts.append(
            f"SATURATING: Monitor Total Sales (not just Ads Sales) daily. "
            f"If Total Sales holds after reduction, trim further next cycle."
        )

    if is_opp:
        parts.append(
            f"REVENUE OPPORTUNITY: At {eff / portfolio_avg_eff:.1f}x portfolio avg efficiency, "
            f"additional budget beyond Rs{target_total:,.0f} would generate strong returns."
        )

    return " ".join(parts)
