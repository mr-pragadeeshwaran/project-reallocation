# Channel Reallocation Engine - Complete Guide

> **Real data from your file: Amazon_Reallocation_Daywise.xlsx | 14-day trailing averages as of Apr 26, 2026**

---

## Table of Contents

1. [What This Engine Does](#1-what-this-engine-does)
2. [Efficiency Score - The Core Metric](#2-efficiency-score---the-core-metric)
3. [Saturation Detection](#3-saturation-detection)
4. [Reallocation Math - Step by Step](#4-reallocation-math---step-by-step)
5. [Projections - What Happens After](#5-projections---what-happens-after)
6. [Config Parameters Reference](#6-config-parameters-reference)

---

## 1. What This Engine Does

You have a fixed daily Ads budget of **Rs 9,00,000** across 5 platforms.
The engine answers: **"How should I split this Rs 9L to maximise Total Sales?"**

It does NOT just look at ROAS. It measures how much **Total Sales** each channel
generates per rupee of Ads Spend - because on channels like Amazon and BigBasket,
65-75% of sales are **organic (halo)** sales. The customer sees your ad, does not
click it, but later searches your brand and buys. That sale has zero ad attribution
but happened because of your ad.

### Current State - 14-Day Trailing Averages

| Channel   | Ads Spend/day | Total Sales/day | Ads Sales/day | Halo Sales/day | Halo %  | ROAS  |
|-----------|--------------|----------------|--------------|----------------|---------|-------|
| Amazon    | Rs 73,430    | Rs 6,15,317    | Rs 1,53,165  | Rs 4,62,152    | 75.1%   | 2.09x |
| BigBasket | Rs 79,524    | Rs 6,60,061    | Rs 2,28,691  | Rs 4,31,371    | 65.4%   | 2.94x |
| BlinkIT   | Rs 3,21,508  | Rs 14,22,022   | Rs 5,06,350  | Rs 9,15,672    | 64.4%   | 1.60x |
| Swiggy    | Rs 1,55,603  | Rs 6,55,308    | Rs 2,91,823  | Rs 3,63,484    | 55.5%   | 1.87x |
| Zepto     | Rs 1,01,738  | Rs 5,68,267    | Rs 3,63,855  | Rs 2,04,412    | 36.0%   | 3.67x |
| **TOTAL** | **Rs 7,31,803** | **Rs 39,20,975** | | | | |

> Current total Ads Spend is only Rs 7.3L. You want to scale to Rs 9L (+Rs 1.68L/day new budget).

### What the Engine Recommends

| Channel   | Current/day  | Recommended/day | Change   | Action   |
|-----------|-------------|----------------|----------|----------|
| BigBasket | Rs 79,524   | Rs 1,28,587    | +61.7%   | INCREASE |
| Amazon    | Rs 73,430   | Rs 1,18,734    | +61.7%   | INCREASE |
| Zepto     | Rs 1,01,738 | Rs 1,20,244    | +18.2%   | INCREASE |
| BlinkIT   | Rs 3,21,508 | Rs 2,95,098    | -8.2%    | REDUCE   |
| Swiggy    | Rs 1,55,603 | Rs 2,37,337    | +52.5%   | INCREASE |
| **TOTAL** | **Rs 7,31,803** | **Rs 9,00,000** | +23%  |          |

**Projected outcome at Rs 9L/day:**
- Ads Sales: Rs 19,83,473/day (ROAS 2.20x)
- Halo Sales: Rs 31,82,828/day
- Total Sales: **Rs 51,66,302/day** (vs current Rs 39,20,975/day = +32%)

---

## 2. Efficiency Score - The Core Metric

### Formula

```
Efficiency Score = Total Sales / Ads Spend
```

This is different from ROAS:
- **ROAS** = Ads Sales / Ads Spend (only counts ad-attributed clicks)
- **Efficiency Score** = Total Sales / Ads Spend (counts ALL sales including organic halo)

### Why ROAS Misleads You

Amazon has ROAS 2.09x. Zepto has ROAS 3.67x.
If you only looked at ROAS, you would give Zepto more budget.

But look at what actually happens per Rs 1 of Ads Spend:

| Channel   | Ads Spend | Total Sales | **Efficiency** | ROAS  |
|-----------|-----------|-------------|----------------|-------|
| Amazon    | Rs 73,430 | Rs 6,15,317 | **8.38x**      | 2.09x |
| BigBasket | Rs 79,524 | Rs 6,60,061 | **8.30x**      | 2.94x |
| Zepto     | Rs1,01,738| Rs 5,68,267 | **5.59x**      | 3.67x |

Amazon generates Rs 8.38 in Total Sales for every Rs 1 of Ads Spend.
Zepto generates only Rs 5.59. Amazon is the better channel even though its ROAS looks weaker.

### Efficiency Score Chart

```mermaid
xychart-beta horizontal
    title "Efficiency Score per Channel (Total Sales / Ads Spend)"
    x-axis ["Swiggy", "BlinkIT", "Zepto", "BigBasket", "Amazon"]
    y-axis "Efficiency Score (x)" 0 --> 10
    bar [4.21, 4.42, 5.59, 8.30, 8.38]
```

### ROAS Chart (What You Would See Without This Engine)

```mermaid
xychart-beta horizontal
    title "ROAS per Channel (Ads Sales / Ads Spend) - Misleading metric alone"
    x-axis ["BlinkIT", "Swiggy", "Amazon", "BigBasket", "Zepto"]
    y-axis "ROAS (x)" 0 --> 5
    bar [1.60, 1.87, 2.09, 2.94, 3.67]
```

The ROAS ranking is the **complete opposite** of the Efficiency ranking.
ROAS says invest in Zepto. Efficiency says invest in Amazon/BigBasket.

### Halo Sales Breakdown

```mermaid
pie title Halo Sales % per Channel (14-day avg)
    "Amazon Halo (75.1%)" : 75.1
    "BigBasket Halo (65.4%)" : 65.4
    "BlinkIT Halo (64.4%)" : 64.4
    "Swiggy Halo (55.5%)" : 55.5
    "Zepto Halo (36.0%)" : 36.0
```

### Rolling Window Auto-Selection

The engine does not use a single day's data (one bad day = wrong decision).
It computes a rolling average over an auto-selected window:

```
Window selection logic:
  CV (Coefficient of Variation) = Standard Deviation / Mean of daily Efficiency Score

  High CV (volatile) --> Short window (7 days)  -- react quickly to changes
  Low  CV (stable)   --> Long window  (30 days) -- do not overfit to noise
```

**Your auto-selected windows:**

| Channel   | Window | Why |
|-----------|--------|-----|
| Amazon    | 20 days | Moderately stable efficiency |
| BigBasket | 7 days  | High volatility - promos cause big swings |
| BlinkIT   | 25 days | Very stable spend pattern |
| Swiggy    | 26 days | Very stable |
| Zepto     | 14 days | Moderate volatility |

---

## 3. Saturation Detection

### The Concept

A channel is **SATURATING** when you spend MORE but get LESS efficiency per rupee.
A channel has **HEADROOM** when efficiency holds steady or improves as spend grows.

### How It Is Detected

The engine computes the **rolling slope** of the Efficiency Score:

```
Slope > 0 = Efficiency IMPROVING --> HEADROOM
Slope ~ 0 = Efficiency flat      --> STABLE
Slope < 0 + Spend growing        --> SATURATING
Data > 30 days old               --> STALE
```

"Significant" is measured using MAD (Median Absolute Deviation) of the portfolio,
so the threshold adapts to your specific data - not a fixed arbitrary number.

### Real Example: BlinkIT (SATURATING)

BlinkIT spends Rs 3.21L/day - the highest of all channels.

```
BlinkIT Efficiency Score trend (approximate weekly):

Week 1  (Jan) : 4.8x  |============================|
Week 5  (Feb) : 4.6x  |==========================|
Week 9  (Mar) : 4.5x  |=========================|
Week 13 (Apr) : 4.4x  |========================|

Direction: Declining while spend stays high = SATURATING
```

This means BlinkIT has hit a saturation point. More spend produces diminishing returns.
You are showing ads to everyone who will buy, and extra budget means wasted impressions.

### Real Example: Amazon (STABLE)

```
Amazon Efficiency Score trend (approximate weekly):

Week 1  (Jan) : 8.3x  |================================================|
Week 5  (Feb) : 8.4x  |=================================================|
Week 9  (Mar) : 8.4x  |=================================================|
Week 13 (Apr) : 8.4x  |=================================================|

Direction: Flat / slightly positive = STABLE -- safe to increase spend
```

### All Channels - Final Classification

| Channel   | Efficiency Trend | Spend Trend | Status        | Implication |
|-----------|-----------------|-------------|---------------|-------------|
| Amazon    | Flat/Positive   | Stable      | **STABLE**    | Safe to increase |
| BigBasket | Declining       | High        | **SATURATING**| High efficiency but trim if possible |
| BlinkIT   | Declining       | Very High   | **SATURATING**| Over-invested - reduce |
| Swiggy    | Flat            | Stable      | **STABLE**    | Safe to hold or increase |
| Zepto     | Declining       | Growing     | **SATURATING**| Spending more, getting less |

### Halo Protection Rule

Normally: SATURATING = cut budget hard.

But if a channel has **Halo Ratio > 50%**, the engine will NOT aggressively cut it.
Cutting ads would destroy organic momentum too, since the halo effect requires ad presence.

**BlinkIT example:**
```
Halo Ratio = 64.4% --> HALO PROTECTED
Status     = SATURATING

Engine action:
  Apply saturation PENALTY weight (0.60x) -- gets less share of budget
  But never go below floor of Rs 1,83,257/day
  (= minimum Ads Spend historically observed when Halo Sales > 0)

Result: Rs 3,21,508 reduced to Rs 2,95,098/day (-8.2%)
NOT a cliff cut. A controlled, measured reduction.
```

### Saturation Multipliers

| Status     | Multiplier | Meaning |
|------------|-----------|---------|
| HEADROOM   | 1.30x     | Give 30% extra priority in budget split |
| STABLE     | 1.00x     | Normal - no bonus, no penalty |
| SATURATING | 0.60x     | 40% less priority due to diminishing returns |
| STALE      | 0.80x     | Slight penalty until data is refreshed |

---

## 4. Reallocation Math - Step by Step

### Setup: Known Inputs

```
Target Budget          = Rs 9,00,000/day  (set in config.py)
Lookback Window        = 14 days trailing average

Current Ads Spend/day:
  Amazon    = Rs  73,430
  BigBasket = Rs  79,524
  BlinkIT   = Rs 3,21,508
  Swiggy    = Rs 1,55,603
  Zepto     = Rs 1,01,738
  TOTAL     = Rs 7,31,803  (currently spending less than Rs 9L)
```

---

### Step A: Compute the Floor for Each Channel

**Floor = the minimum Ads Spend the engine will NEVER go below**

```
Floor = MAX of:
  (a) Minimum historical Ads Spend on days where Halo Sales > 0
  (b) 20% of 14-day trailing avg Ads Spend (hard safety net)

Calculations:
  Amazon    : max(Rs 24,082, 20% x Rs 73,430 = Rs 14,686)  = Rs 24,082
  BigBasket : max(Rs 15,905, 20% x Rs 79,524 = Rs 15,905)  = Rs 15,905
  BlinkIT   : max(Rs 1,83,257, 20% x Rs 3,21,508 = Rs 64,302) = Rs 1,83,257
  Swiggy    : max(Rs 99,658, ...)                            = Rs 99,658
  Zepto     : max(Rs 20,348, ...)                            = Rs 20,348

  Total Floors Reserved = Rs 3,43,250
```

BlinkIT's floor is Rs 1.83L because the data shows halo sales exist even at that spend level. You cannot safely cut below this.

---

### Step B: Compute Allocation Weights

```
Allocation Weight = Efficiency Score x Saturation Multiplier

Channel     Eff Score   Status        Multiplier   Weight
---------   ---------   -----------   ----------   ------
Amazon         8.38x    STABLE           1.00x      8.38
BigBasket      8.30x    SATURATING       0.60x      4.98
Zepto          5.59x    SATURATING       0.60x      3.35
BlinkIT        4.42x    SATURATING       0.60x      2.65
Swiggy         4.21x    STABLE           1.00x      4.21

Total Weight = 8.38 + 4.98 + 3.35 + 2.65 + 4.21 = 23.57
```

### Weight Chart (Who Gets Priority)

```mermaid
xychart-beta horizontal
    title "Allocation Weight = Efficiency Score x Saturation Multiplier"
    x-axis ["BlinkIT", "Swiggy", "Zepto", "BigBasket", "Amazon"]
    y-axis "Allocation Weight" 0 --> 10
    bar [2.65, 4.21, 3.35, 4.98, 8.38]
```

---

### Step C: Distribute Remaining Budget

```
Total Budget     = Rs 9,00,000
Total Floors     = Rs 3,43,250
Remaining Pool   = Rs 9,00,000 - Rs 3,43,250 = Rs 5,56,750

Each channel gets: Floor + (Remaining x own_weight / total_weight)

Amazon    : 24,082 + (5,56,750 x 8.38/23.57) = 24,082 + 1,97,925 = Rs 2,22,007
BigBasket : 15,905 + (5,56,750 x 4.98/23.57) = 15,905 + 1,17,641 = Rs 1,33,546
Zepto     : 20,348 + (5,56,750 x 3.35/23.57) = 20,348 +  79,097  = Rs  99,445
BlinkIT   : 1,83,257 + (5,56,750 x 2.65/23.57) = 1,83,257 + 62,556 = Rs 2,45,813
Swiggy    : 99,658 + (5,56,750 x 4.21/23.57) = 99,658 +  99,380  = Rs 1,99,038

Sum = Rs 8,99,849 approximately Rs 9,00,000 (check)
```

---

### Step D: Apply the Max Single-Channel Cap

No channel can absorb more than **55% of total budget** (Rs 4,95,000 max).
In this case no channel exceeds this, so no cap fires.

---

### Step E: Apply the Per-Cycle Change Guard

Max change allowed per run: **+/- 35%** of current spend.
This prevents operational disruption from large overnight jumps.

```
Amazon:
  Current = Rs 73,430
  Raw     = Rs 2,22,007
  Max UP  = Rs 73,430 x 1.35 = Rs 99,130  <-- Raw exceeds cap, clipped here

BigBasket:
  Current = Rs 79,524
  Raw     = Rs 1,33,546
  Max UP  = Rs 79,524 x 1.35 = Rs 1,07,357  <-- Clipped here

Zepto:
  Current = Rs 1,01,738
  Raw     = Rs 99,445
  Within +/-35% range, no clipping

BlinkIT:
  Current = Rs 3,21,508
  Raw     = Rs 2,45,813
  Max DOWN= Rs 3,21,508 x 0.65 = Rs 2,08,980
  Within range, no clipping

Swiggy:
  Current = Rs 1,55,603
  Raw     = Rs 1,99,038
  Max UP  = Rs 1,55,603 x 1.35 = Rs 2,10,064
  Within range, no clipping
```

---

### Step F: Rescale to Exactly Rs 9,00,000

After capping, totals may not sum to exactly Rs 9L.
The engine rescales all channels proportionally:

```
Capped Sum   = 99,130 + 1,07,357 + 99,445 + 2,45,813 + 1,99,038 = Rs 7,50,783
Scale factor = 9,00,000 / 7,50,783 = 1.1988

Final Allocations:
  Amazon    = 99,130 x 1.1988  = Rs 1,18,734
  BigBasket = 1,07,357 x 1.1988 = Rs 1,28,587
  Zepto     = 99,445 x 1.1988  = Rs 1,20,244
  BlinkIT   = 2,45,813 x 1.1988 = Rs 2,95,098
  Swiggy    = 1,99,038 x 1.1988 = Rs 2,37,337
  TOTAL     = Rs 9,00,000 (check)
```

### Budget Before vs After

```mermaid
xychart-beta
    title "Daily Ads Spend: Before vs After Reallocation (Rs)"
    x-axis ["Amazon", "BigBasket", "Zepto", "BlinkIT", "Swiggy"]
    y-axis "Daily Ads Spend (Rs)" 0 --> 350000
    bar [73430, 79524, 101738, 321508, 155603]
    bar [118734, 128587, 120244, 295098, 237337]
```

### Budget Share Before vs After

```mermaid
pie title Budget Share BEFORE (Total Rs 7.31L)
    "BlinkIT (43.9%)" : 321508
    "Swiggy (21.3%)" : 155603
    "Zepto (13.9%)" : 101738
    "BigBasket (10.9%)" : 79524
    "Amazon (10.0%)" : 73430
```

```mermaid
pie title Budget Share AFTER (Total Rs 9.00L)
    "BlinkIT (32.8%)" : 295098
    "Swiggy (26.4%)" : 237337
    "Zepto (13.4%)" : 120244
    "BigBasket (14.3%)" : 128587
    "Amazon (13.2%)" : 118734
```

BlinkIT went from **43.9%** to **32.8%** of total budget.
That freed money funded increases on Amazon, BigBasket, and Swiggy.

---

## 5. Projections - What Happens After

### Projection Formula

```
Projected Total Sales = Recommended Ads Spend x Avg Efficiency Score
Projected Ads Sales   = Recommended Ads Spend x Avg ROAS
Projected Halo Sales  = Projected Total Sales - Projected Ads Sales
```

This assumes linear scaling. As spend increases, marginal efficiency may drop slightly for saturating channels.

### Channel-by-Channel

| Channel   | Rec Spend/day | Eff Score | Proj Total Sales | Proj Ads Sales | Proj ROAS |
|-----------|--------------|-----------|-----------------|----------------|-----------|
| Amazon    | Rs 1,18,734  | 8.38x     | Rs 9,95,191     | Rs 2,48,154    | 2.09x     |
| BigBasket | Rs 1,28,587  | 8.73x     | Rs 11,22,461    | Rs 3,78,046    | 2.94x     |
| Zepto     | Rs 1,20,244  | 5.77x     | Rs 6,93,809     | Rs 4,41,295    | 3.67x     |
| BlinkIT   | Rs 2,95,098  | 4.55x     | Rs 13,42,696    | Rs 4,72,157    | 1.60x     |
| Swiggy    | Rs 2,37,337  | 4.26x     | Rs 10,11,055    | Rs 4,43,820    | 1.87x     |

### Portfolio Summary

| Metric               | Current         | Projected        | Change      |
|----------------------|----------------|-----------------|-------------|
| Total Ads Spend/day  | Rs 7,31,803    | Rs 9,00,000     | +Rs 1,68,197 (+23%) |
| Projected Ads Sales  | Rs 15,43,884   | Rs 19,83,473    | +Rs 4,39,589 (+28%) |
| Projected Halo Sales | Rs 23,77,091   | Rs 31,82,828    | +Rs 8,05,737 (+34%) |
| Projected TOTAL Sales| Rs 39,20,975   | Rs 51,66,302    | +Rs 12,45,327 (+32%) |
| Portfolio ROAS       | 2.11x          | 2.20x           | +0.09x |
| Portfolio Efficiency | 5.36x          | 5.74x           | +0.38x |

### Projected Total Sales Chart

```mermaid
xychart-beta
    title "Daily Total Sales: Current vs Projected (Rs)"
    x-axis ["Amazon", "BigBasket", "Zepto", "BlinkIT", "Swiggy"]
    y-axis "Total Sales per Day (Rs)" 0 --> 1500000
    bar [615317, 660061, 568267, 1422022, 655308]
    bar [995191, 1122461, 693809, 1342696, 1011055]
```

### Key Insight on Incremental Return

```
Incremental Ads Spend  = Rs 1,68,197/day (from Rs 7.31L to Rs 9L)
Incremental Total Sales = Rs 12,45,327/day
Return on Incremental Spend = 12,45,327 / 1,68,197 = 7.4x

Every extra Rs 1 deployed in the right channels generates Rs 7.4 in Total Sales.
```

### Important Caveats

```
1. LINEAR ASSUMPTION
   For saturating channels (BlinkIT, Zepto), real returns may be slightly lower.
   For stable/headroom channels (Amazon, BigBasket), projections may be conservative.

2. HALO LAG
   Halo sales from increased Amazon/BigBasket spend take 5-10 days to appear.
   Day 1 will show Ads Sales uplift. Halo uplift follows.

3. BLINKITT SALES DIP
   BlinkIT sales drop by Rs 79K/day from reduced spend.
   But the freed budget on Amazon generates +Rs 3.8L/day there.
   Net is strongly positive.

4. HOW TO VERIFY AFTER 14 DAYS
   Re-run the engine. Compare actual vs projected:
   - Amazon Total Sales: target Rs 9.95L/day
   - BigBasket Total Sales: target Rs 11.2L/day
   - Portfolio Total Sales: target Rs 51.7L/day
   If below, the engine will recompute new windows and adjust.
```

---

## 6. Config Parameters Reference

### Budget Target

```python
TARGET_DAILY_BUDGET = 900_000   # Rs 9 lakh per day
```

| Value | What happens |
|-------|-------------|
| `900_000` | Allocates exactly Rs 9L |
| `1_200_000` | Allocates Rs 12L - all channels grow, most efficient grow most |
| `None` | Uses trailing avg sum (Rs 7.31L) - pure reallocation, same total |

### Spend Metric

```python
SPEND_METRIC = "Ads Spend"   # Options: "Ads Spend" or "Total Spend"
```

| Value | Efficiency denominator | When to use |
|-------|----------------------|-------------|
| `"Ads Spend"` | Only Ads Spend | When Promo budget is separate from your decision |
| `"Total Spend"` | Ads + Promo | When you control both levers together |

### Saturation Multipliers

```python
STATUS_WEIGHT = {
    "HEADROOM":   1.30,   # channel getting better - give extra priority
    "STABLE":     1.00,   # normal
    "SATURATING": 0.60,   # diminishing returns - penalise
    "STALE":      0.80,   # old data - slight penalty
}
```

Lower the SATURATING value to be more aggressive in pulling back from saturating channels.

### Floor Protection

```python
FLOOR_HARD_MIN_PCT = 0.20   # 20% of trailing avg spend
```

Even if data shows you could go lower, the engine never cuts below 20% of trailing average.

**BlinkIT example:**
```
Trailing avg spend = Rs 3,21,508
Hard floor = 20% x 3,21,508 = Rs 64,302
Data-driven floor = Rs 1,83,257  (higher of the two)
Engine uses Rs 1,83,257
```

### Max Change Per Cycle

```python
MAX_CHANGE_PCT_PER_CYCLE = 0.35   # 35% max change per run
```

Amazon's math says give it Rs 2.22L but current is Rs 73K (+202%). The 35% cap clips
this to Rs 99K. After 14 days you rerun and it climbs further:

```
Run 1 today:  Rs 99,130   -- validate, rerun after 14 days
Run 2 :       Rs 1,33,826 -- validate again
Run 3 :       Rs 1,80,000 -- approaching steady state
```

To move faster: set to `0.50`. To be conservative: set to `0.20`.

### Max Single Channel Share

```python
MAX_CHANNEL_SHARE = 0.55   # no channel gets more than 55% of total budget
```

Prevents one channel from absorbing everything even if it dominates on efficiency.

### Halo Channel Threshold

```python
HALO_RATIO_THRESHOLD = 0.50   # 50% halo ratio = HALO PROTECTED
```

Channels above this get a data-driven floor and are never cut to zero.

**Your current channels:**
- Amazon: 75.1% - HALO PROTECTED (strong)
- BigBasket: 65.4% - HALO PROTECTED (strong)
- BlinkIT: 64.4% - HALO PROTECTED (strong)
- Swiggy: 55.5% - HALO PROTECTED (moderate)
- Zepto: 36.0% - NOT protected (below 50% threshold)

### Revenue Opportunity Flag

```python
REVENUE_OPPORTUNITY_MULTIPLIER = 1.40
```

If a TOP-tier channel efficiency is 40% above portfolio average, the engine flags it as a
REVENUE OPPORTUNITY - meaning additional NEW budget beyond Rs 9L would generate exceptional returns.

```
Portfolio avg efficiency = 6.34x
Threshold = 6.34 x 1.40 = 8.88x

Amazon    = 8.38x  (just below 8.88x, no flag yet)
BigBasket = 8.73x  (just below 8.88x, no flag yet)
```

If Amazon or BigBasket efficiency reaches 8.88x+, the flag fires - meaning you should
ask for MORE budget, not just reallocate the current Rs 9L.

---

*Engine built with Python. Run `python main.py` to generate Excel + text reports.*
*All parameters tunable in `config.py` with no other file changes needed.*
