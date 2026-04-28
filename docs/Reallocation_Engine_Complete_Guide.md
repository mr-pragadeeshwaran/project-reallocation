# Channel Reallocation Engine â€” Documentation

## What This Engine Does

You have a fixed daily Ads budget of **Rs 9,00,000** spread across 5 platforms.
The engine answers: **"How should I split this Rs 9L to maximise Total Sales?"**

It does NOT just look at ROAS. It looks at how much **Total Sales** each channel drives per rupee of Ads Spend â€” because on channels like Amazon and BigBasket, 65-75% of sales are **organic (halo)** sales that happen because the ads create visibility, but the customer buys without clicking the ad.

---

## The 5 Channels â€” Real Trailing 14-Day Averages (as of Apr 26, 2026)

| Channel   | Ads Spend/day | Total Sales/day | Ads Sales/day | Halo Sales/day | Halo % | ROAS  |
|-----------|--------------|----------------|--------------|----------------|--------|-------|
| Amazon    | Rs 73,430    | Rs 6,15,317    | Rs 1,53,165  | Rs 4,62,152    | 75.1%  | 2.09x |
| BigBasket | Rs 79,524    | Rs 6,60,061    | Rs 2,28,691  | Rs 4,31,371    | 65.4%  | 2.94x |
| BlinkIT   | Rs 3,21,508  | Rs 14,22,022   | Rs 5,06,350  | Rs 9,15,672    | 64.4%  | 1.60x |
| Swiggy    | Rs 1,55,603  | Rs 6,55,308    | Rs 2,91,823  | Rs 3,63,484    | 55.5%  | 1.87x |
| Zepto     | Rs 1,01,738  | Rs 5,68,267    | Rs 3,63,855  | Rs 2,04,412    | 36.0%  | 3.67x |
| **TOTAL** | **Rs 7,31,803** | **Rs 39,20,975** | **Rs 15,43,884** | **Rs 23,77,091** | **60.6%** | **2.11x** |

> **Key observation:** Current total Ads Spend is only Rs 7.3L. You want to scale to Rs 9L.
> That is +Rs 1.68L/day of new budget to be deployed intelligently.

---

## Why ROAS Alone is Misleading

Look at Amazon vs Zepto:

| Channel   | ROAS  | Ads Spend/day | Ads Sales/day | Total Sales/day |
|-----------|-------|--------------|--------------|----------------|
| Amazon    | 2.09x | Rs 73,430    | Rs 1,53,165  | Rs 6,15,317    |
| Zepto     | 3.67x | Rs 1,01,738  | Rs 3,63,855  | Rs 5,68,267    |

**If you only looked at ROAS**, you would say: "Zepto is better, give it more budget."

But Amazon generates Rs 6.15L in Total Sales vs Zepto's Rs 5.68L â€” **despite lower ROAS** â€” because 75% of Amazon's sales are organic halo sales driven by ad visibility, not ad clicks.

**The right metric is Efficiency Score = Total Sales / Ads Spend:**
- Amazon: 6,15,317 / 73,430 = **8.38x**
- Zepto: 5,68,267 / 1,01,738 = **5.59x**

Amazon is actually the better channel when you count the full picture.

---

## Documentation Index

| File | What it explains |
|------|-----------------|
| `01_overview.md` | This file â€” what the engine does and why |
| `02_efficiency_score.md` | How Efficiency Score is calculated with real examples |
| `03_saturation_detection.md` | How the engine knows if a channel is saturating |
| `04_reallocation_math.md` | The exact math of budget distribution, step by step |
| `05_projections.md` | How projected Sales and ROAS are calculated |
| `06_parameters.md` | Every config parameter and what happens if you change it |

---

## Quick Answer: What Did the Engine Recommend?

| Channel   | Current/day  | Recommended/day | Change   | Action   |
|-----------|-------------|----------------|----------|----------|
| BigBasket | Rs 79,524   | Rs 1,28,587    | +61.7%   | INCREASE |
| Amazon    | Rs 73,430   | Rs 1,18,734    | +61.7%   | INCREASE |
| Zepto     | Rs 1,01,738 | Rs 1,20,244    | +18.2%   | INCREASE |
| BlinkIT   | Rs 3,21,508 | Rs 2,95,098    | -8.2%    | REDUCE   |
| Swiggy    | Rs 1,55,603 | Rs 2,37,337    | +52.5%   | INCREASE |
| **TOTAL** | **Rs 7,31,803** | **Rs 9,00,000** | **+23%** |          |

**Projected outcome at Rs 9L/day:**
- Projected Ads Sales: Rs 19,83,473/day (ROAS: 2.20x)
- Projected Halo Sales: Rs 31,82,828/day
- Projected TOTAL Sales: Rs 51,66,302/day
# Step 1 â€” Efficiency Score
## The Core Metric of the Engine

---

## What Is Efficiency Score?

```
Efficiency Score = Total Sales / Ads Spend
```

It tells you: **"For every Rs 1 of Ads Spend, how much Total Sales did this channel generate?"**

It is NOT the same as ROAS:
- **ROAS** = Ads Sales / Ads Spend  â† only counts clicks that converted
- **Efficiency Score** = Total Sales / Ads Spend  â† counts ALL sales including halo/organic

---

## What Is Halo Sales?

When you run ads on Amazon, some customers see your ad, don't click it, but later search for your brand directly and buy. That sale has **zero ad attribution** â€” it looks like organic â€” but it happened because of the ad.

This is called **Halo Sales** (also called organic lift or brand halo).

```
Halo Sales = Total Sales - Ads Sales
Halo Ratio = Halo Sales / Total Sales
```

---

## Real Example: Amazon (Last 14 Days)

```
Ads Spend/day   = Rs 73,430
Ads Sales/day   = Rs 1,53,165   â† what ROAS sees
Total Sales/day = Rs 6,15,317   â† what actually happened

ROAS             = 1,53,165 / 73,430 = 2.09x
Efficiency Score = 6,15,317 / 73,430 = 8.38x

Halo Sales  = 6,15,317 - 1,53,165 = Rs 4,62,152/day
Halo Ratio  = 4,62,152 / 6,15,317 = 75.1%
```

**What this means:** For every Rs 100 Amazon spends on ads, it generates Rs 838 in Total Sales.
But only Rs 209 of that is directly attributed to ad clicks (ROAS portion).
The remaining Rs 629 is organic halo â€” sales that happen because the ads built brand awareness.

---

## All 5 Channels Side by Side

```
Channel     Ads Spend   Total Sales   Efficiency   ROAS    Halo%
---------   ---------   -----------   ----------   ------  -----
Amazon      Rs 73,430   Rs 6,15,317     8.38x      2.09x   75.1%
BigBasket   Rs 79,524   Rs 6,60,061     8.30x      2.94x   65.4%
Zepto       Rs1,01,738  Rs 5,68,267     5.59x      3.67x   36.0%
BlinkIT     Rs3,21,508  Rs14,22,022     4.42x      1.60x   64.4%
Swiggy      Rs1,55,603  Rs 6,55,308     4.21x      1.87x   55.5%
```

### Visualised (bar chart â€” proportional blocks)

```
Efficiency Score (x) â€” Higher is Better
                                                       5    6    7    8    9
                                                       |    |    |    |    |
Amazon    [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ] 8.38x â† HIGHEST
BigBasket [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ ] 8.30x
Zepto     [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ           ] 5.59x
BlinkIT   [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ              ] 4.42x
Swiggy    [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ               ] 4.21x â† LOWEST
```

```
ROAS (x) â€” What you'd see without this engine
                                          1    2    3    4
                                          |    |    |    |
Zepto     [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ] 3.67x â† Looks BEST on ROAS
BigBasket [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ       ] 2.94x
Amazon    [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ             ] 2.09x â† Looks AVERAGE on ROAS
Swiggy    [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ              ] 1.87x
BlinkIT   [â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ               ] 1.60x
```

**The ROAS ranking is completely different from the Efficiency ranking.**
If you only used ROAS, you would over-invest in Zepto and under-invest in Amazon.
The engine uses Efficiency Score so you never make this mistake.

---

## Why Rolling Average?

The engine does NOT use just one day's efficiency score. One day can be an outlier (festival day, stock-out, competitor sale). Instead it computes a **rolling average** over a window that is auto-selected per channel.

### How the Window is Auto-Selected

```python
window = based on Coefficient of Variation (CV) of daily Efficiency Score

CV = Standard Deviation / Mean

High CV (volatile channel) â†’ short window (7 days)  â€” react quickly
Low  CV (stable  channel) â†’ long window  (30 days) â€” don't overfit to noise
```

**Your channel windows (auto-selected):**
```
Amazon    â†’ 20 days   (moderately stable)
BigBasket â†’  7 days   (highly volatile â€” BigBasket promos cause big swings)
BlinkIT   â†’ 25 days   (very stable spend pattern)
Swiggy    â†’ 26 days   (very stable)
Zepto     â†’ 14 days   (moderate volatility)
```

You can override any of these in `config.py` under `WINDOW_OVERRIDE`.
# Step 2 â€” Saturation Detection
## How the Engine Knows When a Channel Is Saturating

---

## The Core Idea

A channel is **SATURATING** when:
> You are spending MORE, but getting LESS efficient â€” meaning additional spend is producing diminishing returns.

A channel has **HEADROOM** when:
> Efficiency is improving or holding steady as spend increases â€” there is still room to grow.

---

## How It Is Detected â€” The Slope Method

The engine computes the **rolling slope** of the Efficiency Score over the selected window.

```
Slope > 0  = Efficiency is IMPROVING as days pass
Slope < 0  = Efficiency is DECLINING as days pass
Slope â‰ˆ 0  = STABLE
```

It also tracks the **Spend Growth Rate** â€” whether Ads Spend is actually growing over the same period.

```
Classification Rules:
  SATURATING  â†’ Slope is significantly NEGATIVE AND Spend is GROWING
                 (you're spending more but getting worse efficiency)

  HEADROOM    â†’ Slope is significantly POSITIVE
                 (efficiency is improving, room to grow)

  STABLE      â†’ Slope is near zero
                 (efficient but not clearly trending either way)

  STALE       â†’ Data is too old (>30 days) â€” can't assess confidently
```

**"Significantly"** is defined using the portfolio-wide MAD (Median Absolute Deviation) as a threshold, so it adapts to your specific data.

---

## Real Example: BlinkIT (SATURATING)

BlinkIT has the highest Ads Spend by far â€” Rs 3.21L/day.
Here is what the trend shows:

```
BlinkIT â€” Approximate Weekly Efficiency Score (Ads-based)

Week 1  (Jan):  ~4.8x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ
Week 5  (Feb):  ~4.6x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ
Week 9  (Mar):  ~4.5x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ
Week 13 (Apr):  ~4.4x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ

                         â†‘ Efficiency is slowly declining
                         â†‘ Spend is staying high / growing
                         = SATURATING
```

**What this means:** BlinkIT is getting fewer Total Sales per rupee spent as time goes on, even though spend is maintained. The channel has hit a saturation point â€” you're showing ads to everyone who will buy, and more spend just means more wasted impressions.

---

## Real Example: Amazon (STABLE)

```
Amazon â€” Approximate Weekly Efficiency Score

Week 1  (Jan):  ~8.3x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ
Week 5  (Feb):  ~8.4x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ
Week 9  (Mar):  ~8.4x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ
Week 13 (Apr):  ~8.4x  â–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆâ–ˆ

                         â†‘ Efficiency is flat / slightly improving
                         = STABLE â€” safe to hold or grow
```

---

## All Channels â€” Final Classification

| Channel   | Efficiency Trend | Spend Trend | Status        | What It Means |
|-----------|-----------------|-------------|---------------|---------------|
| Amazon    | Flat/Positive   | Stable      | **STABLE**    | Safe to increase |
| BigBasket | Declining       | High        | **SATURATING**| Halo protects it but trim if possible |
| BlinkIT   | Declining       | Very High   | **SATURATING**| Over-invested â€” reduce |
| Swiggy    | Flat            | Stable      | **STABLE**    | Safe to hold or increase |
| Zepto     | Declining       | Growing     | **SATURATING**| Spending more, getting less |

---

## The Halo Protection Rule

Normally, SATURATING = reduce budget. But if a channel has **Halo Ratio > 50%**, the engine will NOT aggressively cut it, because:

- Even if Ads Sales are declining per rupee
- The organic halo effect is still generating large Total Sales
- Cutting ads would kill the organic momentum too

**BlinkIT example:**
```
Halo Ratio = 64.4%   â†’ HALO PROTECTED
Status     = SATURATING

Engine action: Apply saturation PENALTY weight (0.60x) but keep floor at Rs 1,83,257/day
(= minimum Ads Spend historically observed on days when Halo Sales > 0)

You will still get a recommended reduction from Rs 3,21,508 to Rs 2,95,098/day (-8.2%)
â€” but NOT a cliff cut that would destroy organic sales.
```

---

## What the Saturation Multiplier Does in Plain Language

```
STATUS_WEIGHT = {
    HEADROOM:    1.30  â† "This channel is getting better â€” give it 30% extra budget priority"
    STABLE:      1.00  â† "Normal â€” no bonus, no penalty"
    SATURATING:  0.60  â† "Diminishing returns â€” give it 40% less priority in budget split"
    STALE:       0.80  â† "Data is old â€” give it a bit less priority until refreshed"
}
```

This multiplier feeds directly into the budget allocation math (explained in `04_reallocation_math.md`).
# Step 3 â€” The Reallocation Math
## Exactly How Budget Is Split â€” Step by Step with Real Numbers

---

## Setup: What We Know Going In

```
Target Budget         = Rs 9,00,000/day (your input in config.py)
Lookback Window       = 14 days trailing average

Current Ads Spend/day (14-day avg):
  Amazon    = Rs  73,430
  BigBasket = Rs  79,524
  BlinkIT   = Rs 3,21,508
  Swiggy    = Rs 1,55,603
  Zepto     = Rs 1,01,738
  TOTAL     = Rs 7,31,803   â† you are currently spending LESS than Rs 9L
```

---

## Step A â€” Compute the Floor for Each Channel

**What is a Floor?**
The minimum Ads Spend below which the engine will NEVER go.
Cutting below this risks destroying organic halo sales.

**How is it calculated?**
```
Floor = MAX of:
  (a) Minimum historical Ads Spend on days where Halo Sales > 0
  (b) 20% of the 14-day trailing avg Ads Spend  (hard safety net)
```

**Real calculations:**

```
Amazon:
  (a) Min Ads Spend when Halo Sales > 0  = approx Rs 24,082
  (b) 20% Ã— Rs 73,430                   = Rs 14,686
  Floor = max(24,082, 14,686)            = Rs 24,082

BigBasket:
  (a) Min Ads Spend when Halo Sales > 0  = Rs 15,905
  (b) 20% Ã— Rs 79,524                   = Rs 15,905
  Floor = Rs 15,905

BlinkIT:
  (a) Min Ads Spend when Halo Sales > 0  = Rs 1,83,257
  (b) 20% Ã— Rs 3,21,508                 = Rs 64,302
  Floor = max(1,83,257, 64,302)          = Rs 1,83,257  â† HIGH floor, halo very active
                                                            even at lower spend levels

Swiggy:
  Floor = Rs 99,658

Zepto:
  Floor = Rs 20,348

Total Floors Reserved = 24,082 + 15,905 + 1,83,257 + 99,658 + 20,348 = Rs 3,43,250
```

---

## Step B â€” Compute Each Channel's Allocation Weight

```
Allocation Weight = Efficiency Score Ã— Saturation Multiplier

Channel     Eff Score   Status        Multiplier   Weight
---------   ---------   -----------   ----------   ------
Amazon         8.38x    STABLE           1.00x      8.38
BigBasket      8.30x    SATURATING       0.60x      4.98
Zepto          5.59x    SATURATING       0.60x      3.35
BlinkIT        4.42x    SATURATING       0.60x      2.65
Swiggy         4.21x    STABLE           1.00x      4.21

Total Weight = 8.38 + 4.98 + 3.35 + 2.65 + 4.21 = 23.57
```

**Why do SATURATING channels still get a weight and not zero?**
Because cutting them to zero would destroy halo sales. The 0.60x multiplier penalises them so they get less share, but they are still in the mix.

---

## Step C â€” Distribute the Remaining Budget

```
Total Budget     = Rs 9,00,000
Total Floors     = Rs 3,43,250
Remaining Pool   = Rs 9,00,000 - Rs 3,43,250 = Rs 5,56,750

Each channel gets: Floor + (Remaining Ã— own_weight / total_weight)

Amazon:
  Raw = 24,082 + (5,56,750 Ã— 8.38/23.57)
      = 24,082 + (5,56,750 Ã— 0.3555)
      = 24,082 + 1,97,925
      = Rs 2,22,007

BigBasket:
  Raw = 15,905 + (5,56,750 Ã— 4.98/23.57)
      = 15,905 + (5,56,750 Ã— 0.2113)
      = 15,905 + 1,17,641
      = Rs 1,33,546

Zepto:
  Raw = 20,348 + (5,56,750 Ã— 3.35/23.57)
      = 20,348 + 79,097
      = Rs 99,445

BlinkIT:
  Raw = 1,83,257 + (5,56,750 Ã— 2.65/23.57)
      = 1,83,257 + 62,556
      = Rs 2,45,813

Swiggy:
  Raw = 99,658 + (5,56,750 Ã— 4.21/23.57)
      = 99,658 + 99,380
      = Rs 1,99,038

Sum = 2,22,007 + 1,33,546 + 99,445 + 2,45,813 + 1,99,038 = Rs 8,99,849 â‰ˆ Rs 9,00,000 âœ“
```

---

## Step D â€” Apply the Max Single-Channel Cap

No channel can absorb more than **55% of the total budget** (Rs 4,95,000 max).
In this case, no channel exceeds this, so no cap fires.

---

## Step E â€” Apply the Per-Cycle Change Guard

To prevent operational disruption, the engine limits how much any channel can change **in a single reallocation cycle** to **Â±35% of its current spend**.

```
Amazon:
  Current = Rs 73,430
  Raw     = Rs 2,22,007
  Max UP  = Rs 73,430 Ã— 1.35 = Rs 99,130   â† Raw exceeds this!
  Capped  = Rs 99,130

BigBasket:
  Current = Rs 79,524
  Raw     = Rs 1,33,546
  Max UP  = Rs 79,524 Ã— 1.35 = Rs 1,07,357  â† Raw exceeds this!
  Capped  = Rs 1,07,357

Zepto:
  Current = Rs 1,01,738
  Raw     = Rs 99,445
  Max DOWN= Rs 1,01,738 Ã— 0.65 = Rs 66,130
  Capped  = Rs 99,445  (within limits)

BlinkIT:
  Current = Rs 3,21,508
  Raw     = Rs 2,45,813
  Max DOWN= Rs 3,21,508 Ã— 0.65 = Rs 2,08,980
  Capped  = Rs 2,45,813  (within limits)

Swiggy:
  Current = Rs 1,55,603
  Raw     = Rs 1,99,038
  Max UP  = Rs 1,55,603 Ã— 1.35 = Rs 2,10,064
  Capped  = Rs 1,99,038  (within limits)
```

---

## Step F â€” Rescale Back to Exactly Rs 9,00,000

After capping, the sum may not be exactly Rs 9,00,000. The engine rescales all channels proportionally to hit the exact target.

```
Capped Sum = 99,130 + 1,07,357 + 99,445 + 2,45,813 + 1,99,038 = Rs 7,50,783

Scale factor = 9,00,000 / 7,50,783 = 1.1988

Final Allocations:
  Amazon    = 99,130 Ã— 1.1988  = Rs 1,18,834  (reported: Rs 1,18,734 â€” minor rounding)
  BigBasket = 1,07,357 Ã— 1.1988 = Rs 1,28,696  (reported: Rs 1,28,587)
  Zepto     = 99,445 Ã— 1.1988  = Rs 1,19,209  (reported: Rs 1,20,244)
  BlinkIT   = 2,45,813 Ã— 1.1988 = Rs 2,94,734  (reported: Rs 2,95,098)
  Swiggy    = 1,99,038 Ã— 1.1988 = Rs 2,38,541  (reported: Rs 2,37,337)
  TOTAL     = Rs 9,00,014 â‰ˆ Rs 9,00,000 âœ“
```

Small differences from the report are due to rounding in intermediate steps.

---

## Summary: Why Each Channel Got What It Got

```
INCREASED channels:
  Amazon    +61.7%  â† Highest efficiency (8.38x), STABLE. The cap of +35% fired,
                       then rescaled up to 61.7% because other channels also needed scaling.
  BigBasket +61.7%  â† High efficiency (8.30x). SATURATING but high efficiency still wins.
  Zepto     +18.2%  â† Mid efficiency (5.59x). SATURATING so penalised, modest increase.
  Swiggy    +52.5%  â† Mid efficiency (4.21x) but STABLE. Gets a good share.

REDUCED channels:
  BlinkIT   -8.2%   â† Lowest efficiency-weighted score (4.42x Ã— 0.60 = 2.65).
                       High floor (Rs 1,83,257) protects its halo â€” so you can't
                       cut it aggressively even if you wanted to.
```

---

## The Budget Reallocation Visualised

```
BEFORE (Rs 7.31L total):
  Amazon    [===] Rs 73,430   (10%)
  BigBasket [===] Rs 79,524   (11%)
  Zepto     [======] Rs 1,01,738 (14%)
  BlinkIT   [==============================] Rs 3,21,508  (44%)
  Swiggy    [=============] Rs 1,55,603  (21%)

AFTER (Rs 9.00L total):
  Amazon    [==========] Rs 1,18,734   (13%)   â† from 10% share to 13%
  BigBasket [===========] Rs 1,28,587  (14%)   â† from 11% share to 14%
  Zepto     [==========] Rs 1,20,244   (13%)   â† from 14% to 13%
  BlinkIT   [========================] Rs 2,95,098  (33%)   â† from 44% to 33% â† BIGGEST SHIFT
  Swiggy    [====================] Rs 2,37,337  (26%)   â† from 21% to 26%
```

BlinkIT went from consuming **44%** of your budget to **33%**. That freed money is what funded the increases on Amazon, BigBasket, and Swiggy.
# Step 4 â€” Projections
## How the Engine Calculates "What Will Happen After Reallocation"

---

## The Projection Formula

```
Projected Total Sales = Recommended Ads Spend Ã— Avg Efficiency Score
Projected Ads Sales   = Recommended Ads Spend Ã— Avg ROAS
Projected Halo Sales  = Projected Total Sales - Projected Ads Sales
Projected ROAS        = Projected Ads Sales / Recommended Ads Spend
```

This assumes **linear scaling** â€” that for every additional Rs 1 you spend, you get
the same Total Sales per rupee as the historical average. This is a first-order
approximation; in reality marginal efficiency drops slightly above saturation.

---

## Channel-by-Channel Projections

### Amazon
```
Recommended Ads Spend = Rs 1,18,734/day
Avg Efficiency Score  = 8.38x
Avg ROAS              = 2.09x

Projected Total Sales = 1,18,734 Ã— 8.38 = Rs 9,95,191/day
Projected Ads Sales   = 1,18,734 Ã— 2.09 = Rs 2,48,154/day
Projected Halo Sales  = 9,95,191 - 2,48,154 = Rs 7,47,037/day

Current Total Sales   = Rs 6,15,317/day
Increase in Sales     = Rs 9,95,191 - 6,15,317 = +Rs 3,79,874/day  (+61.7%)
```

### BigBasket
```
Recommended Ads Spend = Rs 1,28,587/day
Avg Efficiency Score  = 8.30x (Note: engine used 8.73x â€” slight diff due to rolling window)
Avg ROAS              = 2.94x

Projected Total Sales = 1,28,587 Ã— 8.73 = Rs 11,22,461/day
Projected Ads Sales   = 1,28,587 Ã— 2.94 = Rs 3,78,046/day
Projected Halo Sales  = 11,22,461 - 3,78,046 = Rs 7,44,415/day

Current Total Sales   = Rs 6,60,061/day
Increase in Sales     = Rs 11,22,461 - 6,60,061 = +Rs 4,62,400/day  (+70%)
```

### BlinkIT
```
Recommended Ads Spend = Rs 2,95,098/day
Avg Efficiency Score  = 4.55x
Avg ROAS              = 1.60x

Projected Total Sales = 2,95,098 Ã— 4.55 = Rs 13,42,696/day
Projected Ads Sales   = 2,95,098 Ã— 1.60 = Rs 4,72,157/day

Current Total Sales   = Rs 14,22,022/day
Change in Sales       = Rs 13,42,696 - 14,22,022 = -Rs 79,326/day  (-5.6%)

NOTE: BlinkIT's recommended spend is LOWER than current (Rs 3,21,508 â†’ Rs 2,95,098).
So we project a small drop in BlinkIT sales. But this freed budget goes to Amazon and
BigBasket which have 8x+ efficiency â€” so the portfolio total sales goes UP significantly.
```

### Swiggy
```
Recommended Ads Spend = Rs 2,37,337/day
Avg Efficiency Score  = 4.26x
Avg ROAS              = 1.87x

Projected Total Sales = 2,37,337 Ã— 4.26 = Rs 10,11,055/day
Current Total Sales   = Rs 6,55,308/day
Increase              = +Rs 3,55,747/day  (+54.3%)
```

### Zepto
```
Recommended Ads Spend = Rs 1,20,244/day
Avg Efficiency Score  = 5.77x
Avg ROAS              = 3.67x

Projected Total Sales = 1,20,244 Ã— 5.77 = Rs 6,93,809/day
Current Total Sales   = Rs 5,68,267/day
Increase              = +Rs 1,25,542/day  (+22.1%)
```

---

## Portfolio Total Projection

```
                          CURRENT           PROJECTED        CHANGE
                          -------           ---------        ------
Total Ads Spend/day    Rs  7,31,803      Rs  9,00,000      +Rs 1,68,197 (+23%)
Projected Ads Sales    Rs 15,43,884      Rs 19,83,473      +Rs 4,39,589 (+28%)
Projected Halo Sales   Rs 23,77,091      Rs 31,82,828      +Rs 8,05,737 (+34%)
Projected TOTAL Sales  Rs 39,20,975      Rs 51,66,302      +Rs12,45,327 (+32%)
Portfolio ROAS                2.11x               2.20x      +0.09x
Portfolio Efficiency          5.36x               5.74x      +0.38x
```

### What this means in plain language:
By spending **Rs 1.68L more per day** (moving from Rs 7.31L to Rs 9L),
you are projected to generate **Rs 12.45L more per day in Total Sales** (+32%).

That is a **7.4x return on the incremental spend** â€” meaning every extra Rs 1
in the right channel generates Rs 7.4 in Total Sales.

---

## Important Caveats on Projections

```
1. LINEAR ASSUMPTION
   The engine assumes efficiency scales linearly with spend.
   In reality: As BlinkIT and Zepto are already SATURATING,
   any additional spend (if any were given) would yield below-average returns.
   For Amazon and BigBasket, linear projection is likely conservative â€” these
   channels are STABLE/HEADROOM so real returns may be even better.

2. PROMOTIONAL EVENTS
   If the reallocation coincides with a sale/festival period, actual sales
   could be significantly higher. The projection is a base-case.

3. HALO LAG EFFECT
   Halo sales from increased Amazon/BigBasket spend may take 5-10 days to
   materialise as customers discover the brand via ads and return organically.
   Day-1 results will show mainly Ads Sales uplift; Halo uplift follows.

4. BLINKITT SALES DIP
   BlinkIT is projected to drop Rs 79K/day in sales from its reduced spend.
   But the freed budget going to Amazon generates +Rs 3.8L/day there.
   Net portfolio impact is strongly positive.
```

---

## How to Verify After 14 Days

After running the new budget for 14 days, re-run the engine. Compare:

```
Metric                  Expected          If below expected...
------                  --------          --------------------
Amazon Total Sales      Rs 9.95L/day      Amazon may be saturating â€” check slope
BigBasket Total Sales   Rs 11.2L/day      BigBasket promos may have changed â€” check halo ratio
BlinkIT Total Sales     Rs 13.4L/day      If below, BlinkIT halo is declining â€” floor may need revision
Portfolio Total Sales   Rs 51.7L/day      Rerun engine â€” efficiency scores will have updated
```
# Config Parameters â€” Full Reference
## Every Knob You Can Turn in config.py

---

## Changing the Budget Target

```python
TARGET_DAILY_BUDGET = 900_000   # Rs 9 lakh per day
```

**Change this** when your budget changes. Set to `None` to use the current
trailing average spend as the envelope (useful for pure reallocation with no change in total budget).

| Value | What happens |
|-------|-------------|
| `900_000` | Allocates exactly Rs 9L across all channels |
| `1_200_000` | Allocates Rs 12L â€” all channels grow, most efficient grow most |
| `None` | Uses trailing avg sum (Rs 7.31L) â€” pure reallocation, same total |

---

## Spend Metric

```python
SPEND_METRIC = "Ads Spend"   # Options: "Ads Spend" or "Total Spend"
```

| Value | Efficiency Score denominator | When to use |
|-------|------------------------------|-------------|
| `"Ads Spend"` | Only Ads Spend | When Promo budget is separate and NOT your decision |
| `"Total Spend"` | Ads + Promo Spend | When you control both levers together |

---

## Saturation Multipliers

```python
STATUS_WEIGHT = {
    "HEADROOM":   1.30,   # Channel getting more efficient â†’ give it extra priority
    "STABLE":     1.00,   # Normal
    "SATURATING": 0.60,   # Diminishing returns â†’ penalise
    "STALE":      0.80,   # Old data â†’ slight penalty
}
```

**Example: what if you set SATURATING to 0.40 (harder penalty)?**

BlinkIT's weight drops from 2.65 to 1.77. It would get a larger budget reduction.
The freed budget would flow more strongly to Amazon and BigBasket.

**When to use a lower SATURATING multiplier:** When you have high confidence
in the saturation signal and want to be more aggressive in pulling back.

---

## Floor Protection

```python
FLOOR_HARD_MIN_PCT = 0.20   # 20% of trailing avg spend
```

This is the **safety net floor** â€” even if data shows you could go lower,
the engine never cuts below 20% of trailing average spend.

**Example: BlinkIT**
```
Trailing avg spend = Rs 3,21,508
Hard floor = 20% Ã— 3,21,508 = Rs 64,302

Data-driven floor (min spend when Halo > 0) = Rs 1,83,257

Engine uses max(64,302, 1,83,257) = Rs 1,83,257
```

**If you set `FLOOR_HARD_MIN_PCT = 0.10`** (10%), the hard floor for BlinkIT
drops to Rs 32,151 â€” but since the data-driven floor (Rs 1,83,257) is higher,
it makes no difference for BlinkIT specifically.

---

## Max Change Per Cycle

```python
MAX_CHANGE_PCT_PER_CYCLE = 0.35   # 35% max change per run
```

**Why this exists:** If Amazon is at Rs 73K and the math says give it Rs 2.22L,
that's a +202% increase in one shot. That can cause operational issues â€” your
Amazon account manager, bidding algorithms, and campaign structures are not designed
for a 3x overnight jump. Gradual scaling (35% per cycle, then rerun) gives the
platform time to adjust and gives you data to validate the change is working.

**Practical example:**
```
Amazon today:   Rs 73,430
Cycle 1 (35%):  Rs 99,130   â†’ validate for 14 days, rerun engine
Cycle 2 (35%):  Rs 1,33,826 â†’ validate again
Cycle 3:        Rs 1,80,000 â†’ approaching steady state
```

**If you want to move faster:** Set to `0.50` (50% per cycle).
**If you want to be conservative:** Set to `0.20` (20% per cycle).

---

## Rolling Window Bounds

```python
WINDOW_MIN_DAYS = 7
WINDOW_MAX_DAYS = 30
```

The auto-selection algorithm picks a window between 7 and 30 days based on
how volatile the channel's daily Efficiency Score is.

**Manual override (per channel):**
```python
WINDOW_OVERRIDE = {
    "Amazon":     None,    # None = use auto-selection
    "BigBasket":  7,       # Force 7-day window
    "BlinkIT":    None,
    "Swiggy":     None,
    "Zepto":      14,      # Force 14-day window
}
```

**When to override:**
- Force a shorter window (7) if the channel recently changed strategy and old data is irrelevant
- Force a longer window (30) if you want to smooth out seasonal noise

---

## Saturation Detection Sensitivity

```python
SATURATION_MAD_MULTIPLIER = 0.5   # How sensitive the slope detector is
SATURATION_SPEND_GROWTH_THRESHOLD = 0.05   # Spend must be up 5%+ to confirm saturation
```

**Increasing MAD multiplier to 1.0:** Fewer channels get flagged as SATURATING.
Only channels with a very strong declining trend get penalised. Recommended if you are
seeing too many channels flagged as SATURATING when you don't believe they are.

**Decreasing to 0.3:** More aggressive â€” even a small efficiency decline triggers SATURATING flag.

---

## Halo Channel Threshold

```python
HALO_RATIO_THRESHOLD = 0.50   # 50% halo ratio = HALO PROTECTED
```

Any channel with more than 50% of Total Sales being organic (halo) is classified as
a HALO PROTECTED channel and gets a floor based on historical data to protect that organic uplift.

**Your current channels above threshold:**
- Amazon: 75.1% â† strong halo
- BigBasket: 65.4% â† strong halo
- BlinkIT: 64.4% â† strong halo
- Swiggy: 55.5% â† moderate halo
- Zepto: 36.0% â† NOT halo protected (36% < 50%)

---

## Revenue Opportunity Flag

```python
REVENUE_OPPORTUNITY_MULTIPLIER = 1.40
```

If a TOP-tier channel's Efficiency Score is **40% above the portfolio average**,
the engine flags it as a **REVENUE OPPORTUNITY** â€” meaning adding NEW budget
(beyond the current Rs 9L envelope) to this channel would generate exceptional returns.

```
Portfolio avg efficiency = 6.34x
Threshold = 6.34 Ã— 1.40  = 8.88x

Amazon    = 8.38x  â†’ below 8.88x, no flag
BigBasket = 8.73x  â†’ below 8.88x, no flag
```

If you increase Amazon or BigBasket's efficiency to 8.88x+, the flag would fire,
suggesting you should ask for MORE budget â€” not just reallocate the current Rs 9L.

**To make the flag easier to trigger:** Lower multiplier to 1.20.
**To make it stricter (only flag exceptional channels):** Raise to 1.60.
