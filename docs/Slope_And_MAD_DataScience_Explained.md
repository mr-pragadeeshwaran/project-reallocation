# Slope & MAD — Data Science Deep Dive

> Written for someone who wants to understand the actual math, not just the concept.

---

## PART 1 — How Slope is Really Calculated (Linear Regression)

### The Simple Version (What You Already Know)

Earlier I showed:
```
Slope = (Last value - First value) ÷ Number of gaps
      = (4.4 - 4.8) ÷ 4 = -0.1
```

This works ONLY when data is perfectly straight. Real data is never perfectly straight.
It looks more like this:

```
Day 1: 4.8
Day 2: 4.9   ← went UP slightly (noise)
Day 3: 4.6   ← dropped
Day 4: 4.7   ← went UP slightly (noise)
Day 5: 4.4   ← dropped again
```

If you do (4.4 - 4.8) ÷ 4 = -0.1, you are ignoring Days 2, 3, 4 completely.
That's wasteful and inaccurate.

**The engine uses Linear Regression** — it uses ALL data points to find the best-fit
straight line, then reports the slope of that line.

---

### What Linear Regression Does (Visual)

You have 5 data points. You want to draw ONE straight line that is the "best fit"
through all of them.

```
TROAS
4.9 |      *  (Day 2)
4.8 |  *          ← actual points (messy)
4.7 |          *  (Day 4)
4.6 |      *  (Day 3)
4.5 |  \
4.4 |    \  *  (Day 5)
    |_____\___________  Days
        1  2  3  4  5

    \  = the best-fit line drawn by the engine
```

The slope of that best-fit line is what the engine reports. It accounts for ALL points,
not just the first and last.

---

### How the Engine Computes It (Actual Code)

From `src/troas.py`, line 107:

```python
x = [0, 1, 2, 3, 4]          # Day indices (0 = Day 1, 1 = Day 2, etc.)
y = [4.8, 4.9, 4.6, 4.7, 4.4] # Actual TROAS values

n = 5  (number of points)

slope = (n × Σ(x×y)  -  Σx × Σy)
        ─────────────────────────────
        (n × Σ(x²)   -  (Σx)²)
```

This is the **Ordinary Least Squares (OLS) closed-form formula**. Let me compute it
step by step with actual numbers.

---

### Full Hand Calculation (BlinkIT — 5 days)

**Data:**
```
Day (x)  TROAS (y)  x×y      x²
0        4.8        0×4.8=0  0²=0
1        4.9        1×4.9=4.9  1²=1
2        4.6        2×4.6=9.2  2²=4
3        4.7        3×4.7=14.1 3²=9
4        4.4        4×4.4=17.6 4²=16
```

**Compute the sums:**
```
Σx   = 0+1+2+3+4 = 10
Σy   = 4.8+4.9+4.6+4.7+4.4 = 23.4
Σ(xy)= 0+4.9+9.2+14.1+17.6 = 45.8
Σ(x²)= 0+1+4+9+16 = 30
n    = 5
```

**Plug into the formula:**
```
Numerator   = n × Σ(xy) - Σx × Σy
            = 5 × 45.8  - 10 × 23.4
            = 229.0     - 234.0
            = -5.0

Denominator = n × Σ(x²) - (Σx)²
            = 5 × 30    - 10²
            = 150       - 100
            = 50

Slope = -5.0 ÷ 50 = -0.1
```

**Slope = -0.1** ✅

In this case it matches (last-first)/n because the noise was mild. With messier data,
linear regression gives a more accurate answer by using ALL points.

---

### How Many Data Points Are Used?

The engine uses a **rolling window**. For BlinkIT with window = 25 days, on any given day:

```
For Day 25:  uses Days 1–25     (25 points)
For Day 26:  uses Days 2–26     (25 points)  ← window slides forward
For Day 27:  uses Days 3–27     (25 points)
...
For Day 116: uses Days 92–116   (25 points)  ← the last slope reported
```

So the "latest slope" you see in the report = the slope of the linear regression fit
through the most recent 25 days of data.

**Minimum data requirement:**
```python
min_pts = max(3, window // 2)   # For window=25, min_pts = max(3, 12) = 12
```

The engine won't compute a slope unless there are at least 12 valid (non-NaN) data points
in the window. If fewer exist, it returns NaN instead of a misleading number.

---

### Why Not Just (Last - First) ÷ N?

To understand why linear regression is better, look at this example:

**Channel A:**
```
Day 1: 5.0
Day 2: 4.0   ← huge one-day crash (noise)
Day 3: 5.0
Day 4: 5.0
Day 5: 5.0

(Last - First) ÷ 4 = (5.0 - 5.0) ÷ 4 = 0.0  ✅ Correct (stable)
Linear regression slope ≈ 0.0  ✅ Same answer
```

**Channel B:**
```
Day 1: 5.0
Day 2: 5.0
Day 3: 5.0
Day 4: 5.0
Day 5: 4.0   ← only the last day dropped

(Last - First) ÷ 4 = (4.0 - 5.0) ÷ 4 = -0.25  ← OVERSTATES the decline!
Linear regression slope ≈ -0.15  ← more accurate (4 days were flat, 1 dropped)
```

Linear regression is **resistant to single-point outliers** because all 5 points vote,
not just the first and last.

---

## PART 2 — MAD Explained Like a Data Scientist

### What Problem Are We Solving?

We have a distribution of slope values (hundreds of numbers, one per channel per day).
We want to detect **outliers** — specifically, channels whose slope is suspiciously low
compared to the rest of the portfolio.

In statistics, to detect outliers you need two things:
1. A **centre** (what is "typical"?)
2. A **spread** (how wide is normal variation?)

The most common approach is Mean ± k × Std Dev. But that's fragile with outliers.
The robust approach is **Median ± k × MAD**. That's what the engine uses.

---

### Why Median Instead of Mean?

Think of 9 slopes:
```
-0.001, -0.001, -0.001, -0.001, -0.001, -0.001, -0.001, -0.001, -0.050
```

**Mean** = (8 × -0.001 + -0.050) ÷ 9 = -0.058 ÷ 9 = **-0.0064**

But the ACTUAL centre is clearly -0.001. One outlier (-0.050) dragged the mean far
from where 8 out of 9 values sit.

**Median** = sort and take middle = **-0.001** ✅

The median is unaffected by the outlier. That's why it's called "robust."

In our case: if one channel has an extreme saturation event, it should NOT inflate the
threshold for all other channels. Median prevents that.

---

### Why MAD Instead of Standard Deviation?

Same problem applies to spread. Standard Deviation squares the distances — which amplifies
outliers even more.

```
Values: 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.050

Std Dev:
  Mean = 0.0064
  Distances from mean: 0.0054, 0.0054, ..., 0.0436
  Squared: 0.000029, ..., 0.0019
  Mean of squares: ~0.00027
  Std Dev = √0.00027 ≈ 0.0164

  threshold = 0.5 × 0.0164 = 0.0082   ← inflated by the outlier!

MAD:
  Median = 0.001
  Distances from median: 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.049
  Median of distances = 0.0   ← tight! Reflects the reality that 8/9 values are at 0.001

  threshold = 0.5 × 0.0 ≈ nearly 0
```

MAD correctly reflects that 8 out of 9 slopes are basically the same (tight distribution).
Std Dev gets thrown off by the one outlier.

---

### The Full Picture: What the Distribution Looks Like

Imagine all 580 slope values (5 channels × 116 days) laid out:

```
Frequency
    │
 40 │          ████
 35 │        ████████
 30 │       ██████████
 25 │      ████████████
 20 │    ████████████████
 15 │   ██████████████████
 10 │  ████████████████████
  5 │ ████████████████████████
    │─────────────────────────────  Slope value
       -0.01  -0.005   0   0.005   0.01
              ↑                    ↑
          SATURATING             HEADROOM
          zone                   zone
              ←  MAD threshold  →
```

**Median** = the centre of the bell curve = the "normal" slope
**MAD** = the width of the normal zone

Anything that falls in the left tail (beyond the MAD threshold) → SATURATING
Anything that falls in the right tail → HEADROOM

The engine's `neg_threshold = -0.5 × MAD` is like saying:
> "Flag a channel only if its slope is in the bottom portion of the distribution —
> i.e., genuinely unusual compared to the rest of the portfolio."

---

### Step-by-Step MAD With Real-Scale Numbers

**Imagine the engine collected these 10 slopes (simplified from 580):**

```
Index  Slope
1      -0.002
2      -0.005
3      +0.001
4      -0.008
5      +0.003
6      -0.001
7      +0.006
8      -0.004
9      -0.003
10     +0.002
```

---

**Step 1: Sort**
```
Position  Value
1         -0.008
2         -0.005
3         -0.004
4         -0.003
5         -0.002   ← 5th
6         -0.001   ← 6th
7         +0.001
8         +0.002
9         +0.003
10        +0.006
```

---

**Step 2: Median (centre of the distribution)**
```
n = 10 (even number)
Median = (5th + 6th) ÷ 2 = (-0.002 + -0.001) ÷ 2 = -0.0015
```

This says: "The typical slope in this portfolio right now is -0.0015."
Not zero — slightly negative, meaning most channels are in a mild decline. That's normal.

---

**Step 3: Absolute Deviation from Median (how far each point is from the centre)**

```
Value     |Value - Median|    Deviation
-0.008    |-0.008 - (-0.0015)| = |-0.0065| = 0.0065
-0.005    |-0.005 - (-0.0015)| = |-0.0035| = 0.0035
-0.004    |-0.004 - (-0.0015)| = |-0.0025| = 0.0025
-0.003    |-0.003 - (-0.0015)| = |-0.0015| = 0.0015
-0.002    |-0.002 - (-0.0015)| = |-0.0005| = 0.0005
-0.001    |-0.001 - (-0.0015)| = |+0.0005| = 0.0005
+0.001    |+0.001 - (-0.0015)| = |+0.0025| = 0.0025
+0.002    |+0.002 - (-0.0015)| = |+0.0035| = 0.0035
+0.003    |+0.003 - (-0.0015)| = |+0.0045| = 0.0045
+0.006    |+0.006 - (-0.0015)| = |+0.0075| = 0.0075
```

---

**Step 4: Sort the Deviations**
```
0.0005, 0.0005, 0.0015, 0.0025, 0.0025, 0.0035, 0.0035, 0.0045, 0.0065, 0.0075
```

---

**Step 5: Median of the Deviations → MAD**
```
5th deviation = 0.0025
6th deviation = 0.0035

MAD = (0.0025 + 0.0035) ÷ 2 = 0.003
```

**MAD = 0.003**

This says: "In this portfolio, the typical deviation of any slope from the centre is 0.003.
That is the 'normal width' of the distribution."

---

**Step 6: Set the Threshold**
```
SATURATION_MAD_MULTIPLIER = 0.5

neg_threshold = -0.5 × MAD = -0.5 × 0.003 = -0.0015
```

In plain data science language:
> Any slope below **Median - 0.5 × MAD** is considered significantly below normal and
> triggers the SATURATING flag (if spend is also growing).

This is identical in spirit to `mean - k × std` outlier detection, but using robust
estimators (median, MAD) instead of fragile ones (mean, std).

---

### Summary: Mean/Std vs Median/MAD

| Aspect | Mean + Std Dev | Median + MAD |
|--------|---------------|--------------|
| Centre estimate | Mean | Median |
| Spread estimate | Standard Deviation | MAD |
| Sensitive to outliers? | YES — one extreme value shifts both | NO — immune to outliers |
| Used when? | Data is normally distributed, no outliers | Robust use cases, skewed data |
| Engine uses | ❌ | ✅ |

The engine picks Median + MAD because:
- A single channel in extreme saturation should NOT raise the threshold for everyone
- Ad spend data is typically skewed (a few channels have extreme swings)
- You want the threshold to reflect the "typical" portfolio behaviour, not be distorted by extremes

---

### One More Thing: Rolling (Why Slope Changes Every Day)

The slope is not computed once for the entire history. It is computed **every single day**
using the most recent `window` days.

**For BlinkIT (window = 25):**

```
Day 25:  slope computed from Days 1–25
Day 26:  slope computed from Days 2–26   ← Day 1 dropped, Day 26 added
Day 27:  slope computed from Days 3–27   ← window slides forward by 1
...
Day 116: slope computed from Days 92–116 ← this is the "latest slope" in the report
```

The MAD is then computed across ALL of these rolling slopes for ALL channels
(5 channels × ~100 slope values each = ~500 data points feeding into the MAD).

That's why it's a portfolio-level measure — it accounts for the natural variation in
slopes across all channels across all time, not just one snapshot.
