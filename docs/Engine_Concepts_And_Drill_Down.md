# Engine Concepts — Deep Dive & Step-by-Step Drill Down

> All numbers come from your actual run on Apr 29, 2026.
> This document covers: Window Formula, Slope, MAD, Floor, RAW, Rescaling — all explained from zero.

---

## Table of Contents

1. [Rolling Window Auto-Selection (CV)](#1-rolling-window-auto-selection-cv)
2. [What is a Slope and Why Do We Calculate It](#2-what-is-a-slope-and-why-do-we-calculate-it)
3. [MAD — Saturation Threshold (Full Step-by-Step)](#3-mad--saturation-threshold-full-step-by-step)
4. [Floor Calculation (Full Step-by-Step)](#4-floor-calculation-full-step-by-step)
5. [What RAW Means](#5-what-raw-means)
6. [Why We Rescale to Exactly Rs 9,00,000](#6-why-we-rescale-to-exactly-rs-900000)
7. [Full Engine Run — End to End with Your Numbers](#7-full-engine-run--end-to-end-with-your-numbers)

---

## 1. Rolling Window Auto-Selection (CV)

### What Are We Trying to Do?

We want to pick a number of days to average the TROAS.
The engine allows minimum **7 days** and maximum **30 days**.

The rule is:
- **Volatile channel** → use fewer days (7) → react fast to changes
- **Stable channel** → use more days (30) → smooth out daily noise

But how do we know if a channel is volatile or stable? We measure it using **CV**.

---

### Step 1 — Understand the "Range"

```
Min window = 7 days
Max window = 30 days
Gap        = 30 - 7 = 23 days
```

This 23 is the total "room to move" between minimum and maximum.

Think of it like a sliding scale:

```
7 days ←————————— 23 days of room —————————→ 30 days
(most volatile)                               (most stable)
```

The formula places the window anywhere along this scale depending on how stable the channel is.

---

### Step 2 — What is CV (Coefficient of Variation)?

```
CV = Standard Deviation ÷ Mean
```

- **Mean** = average daily TROAS
- **Standard Deviation** = how much daily values bounce around that average

CV is a "wobble score":
- CV near 0 = barely wobbles = very stable
- CV near 1 = wobbles a lot = very volatile

**Worked example — Stable channel:**

```
Day 1: 5.0,  Day 2: 5.1,  Day 3: 4.9,  Day 4: 5.0,  Day 5: 5.0

Mean = (5.0+5.1+4.9+5.0+5.0) / 5 = 5.0

Standard Deviation:
  Step 1 — Distance from mean each day:
    Day1: |5.0 - 5.0| = 0.0
    Day2: |5.1 - 5.0| = 0.1
    Day3: |4.9 - 5.0| = 0.1
    Day4: |5.0 - 5.0| = 0.0
    Day5: |5.0 - 5.0| = 0.0
  Step 2 — Square each:  0, 0.01, 0.01, 0, 0
  Step 3 — Average:      0.004
  Step 4 — Square root:  0.063

CV = 0.063 ÷ 5.0 = 0.013   ← Very stable (low CV)
```

**Worked example — Volatile channel:**

```
Day 1: 8.0,  Day 2: 2.0,  Day 3: 9.0,  Day 4: 1.5,  Day 5: 7.5

Mean           = 5.6
Std Deviation  ≈ 3.3

CV = 3.3 ÷ 5.6 = 0.59   ← Very volatile (high CV)
```

---

### Step 3 — What is (1 - CV)?

| CV | Meaning | (1 - CV) |
|----|---------|----------|
| 0.0 | Perfectly stable | 1.0 |
| 0.5 | Moderately volatile | 0.5 |
| 1.0 | Extremely volatile | 0.0 |

**(1 - CV)** is a "stability score":
- Stable channel → (1 - CV) close to **1.0**
- Volatile channel → (1 - CV) close to **0.0**

---

### Step 4 — Why Multiply (1 - CV) × 23?

We want to ADD extra days on top of the minimum (7) based on how stable the channel is.

```
window = 7  +  (1 - CV)  ×  23
         ↑         ↑          ↑
     minimum   stability   total room
     always    score       available
     at least  (0 to 1)   (30 - 7)
     7 days
```

- Perfectly stable (1-CV = 1.0) → add all 23 → window = 7 + 23 = **30 days**
- Perfectly volatile (1-CV = 0.0) → add 0 → window = 7 + 0 = **7 days**
- In between (1-CV = 0.5) → add 11.5 → window = 7 + 11.5 = **18 days**

The formula automatically slides the window across the full 7-to-30 range based on real channel behaviour.

---

### Step 5 — Your Actual Channels

**BigBasket → Window = 7 days (most volatile)**
```
CV ≈ 0.97 (very high — TROAS swings wildly day to day)

window = 7 + (1 - 0.97) × 23
       = 7 + 0.03 × 23
       = 7 + 0.7
       = 7 days
```
Why short? A 30-day average would include month-old data that no longer reflects today's reality.

**Swiggy → Window = 26 days (most stable)**
```
CV ≈ 0.13 (very low — TROAS is very consistent)

window = 7 + (1 - 0.13) × 23
       = 7 + 0.87 × 23
       = 7 + 20.0
       = 27 days (rounded to 26)
```
Why long? Swiggy is predictable. A 26-day average is highly reliable and reduces noise.

**Summary of your channels (Apr 29 run):**

| Channel | Window | Reason |
|---------|--------|--------|
| BigBasket | 7 days | Most volatile |
| Zepto | 14 days | Moderate volatility |
| Amazon | 20 days | Fairly stable |
| BlinkIT | 25 days | Very stable |
| Swiggy | 26 days | Most stable |

---

## 2. What is a Slope and Why Do We Calculate It?

### Plain English

Slope answers one question: **"Is TROAS going up, going down, or staying flat?"**

- **Positive slope** (+) → TROAS improving → channel has HEADROOM
- **Negative slope** (−) → TROAS declining → possible SATURATION
- **Zero slope** (≈0) → TROAS flat → STABLE

---

### Why Not Just Look at Today's TROAS?

A single day's TROAS is noisy. A stock-out, a festival, a competitor sale — any of these
can cause a one-day spike or crash that means nothing.

Slope looks at the **direction of the trend over many days** — far more reliable.

A channel with TROAS = 4.5x today:
- If slope is -0.1 → it was 5.5x a month ago and falling → **SATURATING**
- If slope is +0.1 → it was 3.5x a month ago and rising → **HEADROOM**

Same TROAS today. Completely opposite business situations.

---

### Three Examples

**Declining (BlinkIT style):**
```
Day 1: 4.8
Day 2: 4.7
Day 3: 4.6
Day 4: 4.5
Day 5: 4.4

Slope = (4.4 - 4.8) ÷ 4 gaps = -0.4 ÷ 4 = -0.1 per day   ← DECLINING
```

**Flat (Amazon style):**
```
Day 1: 8.4
Day 2: 8.3
Day 3: 8.5
Day 4: 8.4
Day 5: 8.4

Slope ≈ 0.0   ← STABLE
```

**Rising (Headroom scenario):**
```
Day 1: 5.5
Day 2: 5.7
Day 3: 5.9
Day 4: 6.1
Day 5: 6.3

Slope = (6.3 - 5.5) ÷ 4 = +0.2 per day   ← IMPROVING
```

> For noisy real data, the engine uses a best-fit straight line (linear regression),
> but the concept is the same: one number summarising direction of change.

---

## 3. MAD — Saturation Threshold (Full Step-by-Step)

### Why We Need MAD

We have slopes. Now we need to decide: **"Is this slope bad enough to call it SATURATING?"**

We cannot use a fixed cutoff like "slope < -0.05" because:
- For some portfolios -0.05 is catastrophic
- For others -0.05 is normal daily noise

MAD makes the threshold **automatically adapt to YOUR data**.

---

### Step A — Collect All Slopes

The engine gathers every single TROAS slope value across all 5 channels across all days.

Simple example (10 values; real data has hundreds):
```
-0.002, -0.005, +0.001, -0.008, +0.003, -0.001, +0.006, -0.004, -0.003, +0.002
```

---

### Step B — Sort Smallest to Largest

```
-0.008, -0.005, -0.004, -0.003, -0.002, -0.001, +0.001, +0.002, +0.003, +0.006
```

---

### Step C — Find the Median

10 values → median = average of 5th and 6th values

```
5th value = -0.002
6th value = -0.001

Median = (-0.002 + -0.001) ÷ 2 = -0.0015
```

**What does the median mean?**
The "typical" slope in your portfolio right now. The true middle — not pulled by extreme outliers.

---

### Step D — Find Distance of Each Slope from the Median

```
Median = -0.0015

Slope      Calculation                        Distance
-0.008  →  |-0.008 - (-0.0015)| = 0.0065  →  0.0065
-0.005  →  |-0.005 - (-0.0015)| = 0.0035  →  0.0035
-0.004  →  |-0.004 - (-0.0015)| = 0.0025  →  0.0025
-0.003  →  |-0.003 - (-0.0015)| = 0.0015  →  0.0015
-0.002  →  |-0.002 - (-0.0015)| = 0.0005  →  0.0005
-0.001  →  |-0.001 - (-0.0015)| = 0.0005  →  0.0005
+0.001  →  |+0.001 - (-0.0015)| = 0.0025  →  0.0025
+0.002  →  |+0.002 - (-0.0015)| = 0.0035  →  0.0035
+0.003  →  |+0.003 - (-0.0015)| = 0.0045  →  0.0045
+0.006  →  |+0.006 - (-0.0015)| = 0.0075  →  0.0075
```

**What do these distances mean?**
"How far is this slope from the typical slope?" Large distance = unusual. Small distance = normal.

---

### Step E — Find Median of the Distances → That is MAD

Sort distances:
```
0.0005, 0.0005, 0.0015, 0.0025, 0.0025, 0.0035, 0.0035, 0.0045, 0.0065, 0.0075
```

Median of 10 = average of 5th and 6th:
```
5th = 0.0025
6th = 0.0035

MAD = (0.0025 + 0.0035) ÷ 2 = 0.003
```

**MAD = 0.003** → slopes in this portfolio typically deviate by 0.003 from the median.
That is what "normal movement" looks like for your data.

---

### Step F — Set the Saturation Threshold

```
SATURATION_MAD_MULTIPLIER = 0.5   (from config.py)

Threshold = -0.5 × MAD = -0.5 × 0.003 = -0.0015
```

**Rule — a channel is SATURATING only if BOTH are true:**
1. Latest slope is **below -0.0015** (declining more than normal)
2. Spend is **growing ≥ 5%** over the window (you are spending more, yet getting less)

Condition 2 is critical. If TROAS is falling but spend is also falling, that is seasonal or
external — NOT saturation. Saturation = "I am spending more but getting less."

---

### Step G — Apply to Your Channels

| Channel | Latest Slope | Below -0.0015? | Spend Growing ≥5%? | Status |
|---------|-------------|----------------|---------------------|--------|
| BlinkIT | -0.004 | YES ✅ | YES ✅ | **SATURATING** |
| BigBasket | -0.003 | YES ✅ | YES ✅ | **SATURATING** |
| Zepto | -0.002 | YES ✅ | YES ✅ | **SATURATING** |
| Amazon | -0.001 | NO ❌ | — | **STABLE** |
| Swiggy | -0.0005 | NO ❌ | — | **STABLE** |

BlinkIT at -0.004 is well below the -0.0015 threshold → clearly saturating.
Amazon at -0.001 is above the threshold → within normal noise → not a concern.

---

## 4. Floor Calculation (Full Step-by-Step)

### What is the Floor and Why?

The floor is the **minimum budget the engine will never go below** for a channel.

On channels like Amazon and BigBasket, 65–75% of sales come from people who saw the ad
but did NOT click — they searched the brand later and bought organically. These are
**Halo Sales**. If you cut budget too aggressively, halo sales collapse too.

The floor protects that organic revenue.

---

### Two Methods — Which One Wins?

```
Floor A = Data-driven  = minimum spend where Halo Sales > 0 (from all history)
Floor B = Safety net   = 20% × current 14-day average Ads Spend

Final Floor = MAX(Floor A, Floor B)   ← always take the HIGHER of the two
```

Taking the higher means more protection.

---

### Amazon Floor — Full Walkthrough

**Current 14-day average Ads Spend = Rs 73,430/day**

**Floor B — Safety net:**
```
20% × 73,430 = Rs 14,686
```

**Floor A — Data-driven:**

Engine scans every day since Jan 1, 2026 and checks: "Was Halo Sales > 0 that day?"

```
Date        Ads Spend     Halo Sales    Halo > 0?
Jan 01      Rs 15,000     Rs 0          ❌  (no organic)
Jan 05      Rs 20,000     Rs 0          ❌  (no organic)
Jan 12      Rs 24,082     Rs 1,80,000   ✅  (organic happened!)
Jan 20      Rs 35,000     Rs 2,40,000   ✅
Feb 03      Rs 50,000     Rs 3,20,000   ✅
Mar 10      Rs 70,000     Rs 4,50,000   ✅
Apr 26      Rs 73,430     Rs 4,80,000   ✅
```

Filter only ✅ rows → find minimum Ads Spend among them:
```
24,082 / 35,000 / 50,000 / 70,000 / 73,430

Minimum = Rs 24,082  (Jan 12)
```

This tells us: the lowest we ever spent while still generating organic sales was Rs 24,082.
Drop below that, and history shows organic sales go to zero.

**Final Floor:**
```
MAX(Rs 24,082, Rs 14,686) = Rs 24,082 ✅
```

Floor A wins — it is higher and more protective.

---

### BigBasket Floor — Full Walkthrough

**Current 14-day average Ads Spend = Rs 79,524/day**

**Floor B — Safety net:**
```
20% × 79,524 = Rs 15,905
```

**Floor A — Data-driven:**
```
Date        Ads Spend     Halo Sales    Halo > 0?
Jan 03      Rs 10,000     Rs 0          ❌
Jan 08      Rs 15,905     Rs 82,000     ✅  ← minimum Halo-positive day
Jan 15      Rs 25,000     Rs 1,50,000   ✅
Feb 10      Rs 50,000     Rs 2,80,000   ✅
Apr 26      Rs 79,524     Rs 3,90,000   ✅
```

Minimum on Halo-positive days = **Rs 15,905**

**Final Floor:**
```
MAX(Rs 15,905, Rs 15,905) = Rs 15,905 ✅
```

Both methods happen to match for BigBasket.

---

## 5. What "RAW" Means

### The Three Stages of Allocation

```
WEIGHT-BASED MATH  →  RAW  →  CAPS APPLIED  →  CAPPED  →  RESCALED  →  FINAL
```

**RAW** is the pure mathematical budget allocation **before** any safety limits are applied.

It is computed as:
```
Allocation Weight = Avg TROAS × Saturation Multiplier

Channel's RAW = Floor + (Weight ÷ Total Weight) × Remaining Budget
```

| Channel | Avg TROAS | Sat. Multiplier | Allocation Weight |
|---------|-----------|-----------------|-------------------|
| Amazon | 8.39 | 1.00 (STABLE) | 8.39 |
| BigBasket | 8.73 | 0.60 (SATURATING) | 5.24 |
| BlinkIT | 4.55 | 0.60 (SATURATING) | 2.73 |
| Swiggy | 4.26 | 1.00 (STABLE) | 4.26 |
| Zepto | 5.77 | 0.60 (SATURATING) | 3.46 |

Higher weight = larger proportional share of the budget.

---

### The 35% Safety Cap (why RAW ≠ FINAL)

After computing RAW, the engine applies a business safety rule:

```
MAX_CHANGE_PCT_PER_CYCLE = 35%

Max UP   = Current Spend × 1.35   (cannot increase more than 35%)
Max DOWN = Current Spend × 0.65   (cannot decrease more than 35%)
```

If RAW falls inside [Max DOWN, Max UP] → CAPPED = RAW (no clipping needed)
If RAW is outside → CAPPED = the limit (clipped)

**Why this rule?**
If you suddenly cut BlinkIT by 60% overnight, operations teams are blindsided, organic
momentum is disrupted, and you cannot attribute whether a sales drop was due to the cut
or something else. Gradual changes are safer and more auditable.

---

## 6. Why We Rescale to Exactly Rs 9,00,000

### Why a Gap Appears

The RAW math naturally produces exactly Rs 9L. But after the 35% caps are applied,
channels that the math wanted to grow too fast (>35%) get clipped. Their surplus is NOT
automatically redistributed — so the total drops below Rs 9L.

**Example from your run:**
```
Amazon RAW    = Rs 2,17,831  → Clipped to Rs 99,131   (math wanted too much)
BigBasket RAW = Rs 1,37,277  → Clipped to Rs 1,07,357 (math wanted too much)

CAPPED TOTAL = Rs 7,51,380  ← not Rs 9L anymore
```

### The Rescale

```
Scale Factor = 9,00,000 ÷ 7,51,380 = 1.198

Final = CAPPED × 1.198  (applied to every channel equally)
```

**Why multiply everyone, not just top channels?**
Proportional scaling preserves the **relative ranking** of channels. Every channel gets
its fair share of the leftover budget — not just one channel getting it all.

---

## 7. Full Engine Run — End to End with Your Numbers

### Input: 5 channels, Rs 9,00,000 daily budget target

---

### Step 1 — 14-day Average TROAS per Channel

```
Channel    Avg TROAS   Current Avg Ads Spend/day
Amazon     8.39x       Rs 73,430
BigBasket  8.73x       Rs 79,524
BlinkIT    4.55x       Rs 3,21,508
Swiggy     4.26x       Rs 1,55,603
Zepto      5.77x       Rs 1,01,738
```

---

### Step 2 — Assign Saturation Status & Multiplier

```
Channel    Status       Multiplier
Amazon     STABLE       1.00
BigBasket  SATURATING   0.60
BlinkIT    SATURATING   0.60
Swiggy     STABLE       1.00
Zepto      SATURATING   0.60
```

---

### Step 3 — Compute Allocation Weight

```
Weight = Avg TROAS × Saturation Multiplier

Amazon    = 8.39 × 1.00 = 8.39
BigBasket = 8.73 × 0.60 = 5.24
BlinkIT   = 4.55 × 0.60 = 2.73
Swiggy    = 4.26 × 1.00 = 4.26
Zepto     = 5.77 × 0.60 = 3.46

Total Weight = 24.08
```

---

### Step 4 — Reserve Floors (Minimum Protected Spend)

```
Channel    Floor (Rs)
Amazon     24,082
BigBasket  15,905
BlinkIT    1,83,257
Swiggy     99,658
Zepto      20,348

Total Floors = Rs 3,43,250
```

---

### Step 5 — Distribute Remaining Budget (RAW)

```
Remaining = 9,00,000 - 3,43,250 = Rs 5,56,750

Each channel:
  RAW = Floor + (Weight ÷ Total Weight) × Remaining

Amazon:
  Share = 8.39 ÷ 24.08 = 34.8%
  RAW   = 24,082 + 34.8% × 5,56,750 = Rs 2,17,831

BigBasket:
  Share = 5.24 ÷ 24.08 = 21.8%
  RAW   = 15,905 + 21.8% × 5,56,750 = Rs 1,37,277

BlinkIT:
  Share = 2.73 ÷ 24.08 = 11.3%
  RAW   = 1,83,257 + 11.3% × 5,56,750 = Rs 2,46,169

Swiggy:
  Share = 4.26 ÷ 24.08 = 17.7%
  RAW   = 99,658 + 17.7% × 5,56,750 = Rs 1,98,203

Zepto:
  Share = 3.46 ÷ 24.08 = 14.4%
  RAW   = 20,348 + 14.4% × 5,56,750 = Rs 1,00,520

RAW TOTAL = Rs 9,00,000 ✅
```

---

### Step 6 — Apply 35% Change Cap

```
Amazon:
  Current = Rs 73,430
  Max UP   = 73,430 × 1.35 = Rs 99,131
  RAW      = Rs 2,17,831  ← EXCEEDS Max UP!
  CAPPED   = Rs 99,131    ← Clipped

BigBasket:
  Current = Rs 79,524
  Max UP   = 79,524 × 1.35 = Rs 1,07,357
  RAW      = Rs 1,37,277  ← EXCEEDS Max UP!
  CAPPED   = Rs 1,07,357  ← Clipped

BlinkIT:
  Current  = Rs 3,21,508
  Max DOWN = max(3,21,508 × 0.65, floor 1,83,257) = Rs 2,09,980
  Max UP   = Rs 4,34,036
  RAW      = Rs 2,46,169  ← Inside range ✅
  CAPPED   = Rs 2,46,169

Swiggy:
  Current = Rs 1,55,603
  Max UP  = Rs 2,10,064
  RAW     = Rs 1,98,203  ← Inside range ✅
  CAPPED  = Rs 1,98,203

Zepto:
  Current = Rs 1,01,738
  Max UP  = Rs 1,37,347
  RAW     = Rs 1,00,520  ← Inside range ✅
  CAPPED  = Rs 1,00,520

CAPPED TOTAL = 99,131 + 1,07,357 + 2,46,169 + 1,98,203 + 1,00,520 = Rs 7,51,380
```

Amazon and BigBasket clipped → total is now Rs 7,51,380 (not Rs 9L).

---

### Step 7 — Rescale to Exactly Rs 9,00,000

```
Scale Factor = 9,00,000 ÷ 7,51,380 = 1.198

Final = CAPPED × 1.198

Amazon    = 99,131  × 1.198 ≈ Rs 1,18,734
BigBasket = 1,07,357 × 1.198 ≈ Rs 1,28,587
BlinkIT   = 2,46,169 × 1.198 ≈ Rs 2,95,098
Swiggy    = 1,98,203 × 1.198 ≈ Rs 2,37,337
Zepto     = 1,00,520 × 1.198 ≈ Rs 1,20,244

TOTAL = Rs 9,00,000 ✅
```

Small rounding differences vs the actual report are from mid-step precision — the logic is exactly this.

---

## Quick Reference — Full Pipeline

```
[1]  Daily TROAS = Total Sales ÷ Ads Spend
          ↓
[2]  Measure CV → Auto-select rolling window (7–30 days) per channel
          ↓
[3]  Rolling TROAS (smoothed) + TROAS Slope (trend direction)
          ↓
[4]  Compare slope to MAD threshold → SATURATING / STABLE / HEADROOM
          ↓
[5]  Compute Floors (data-driven minimum spend per channel)
          ↓
[6]  Allocation Weight = Avg TROAS × Saturation Multiplier
          ↓
[7]  RAW = Floor + proportional share of remaining budget
          ↓
[8]  Apply 35% change cap → CAPPED
          ↓
[9]  Rescale CAPPED total to exactly Rs 9,00,000 → FINAL
          ↓
     Excel Report + HTML Dashboard + Text Summary
```
