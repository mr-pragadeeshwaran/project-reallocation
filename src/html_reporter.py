"""
src/html_reporter.py — Generates a self-contained HTML report with interactive charts.
"""

import os
import json
from datetime import datetime
import numpy as np
import pandas as pd
import config


TIER_COLOR = {"TOP": "#22c55e", "MID": "#f59e0b", "BOTTOM": "#ef4444"}
STATUS_COLOR = {
    "STABLE": "#22c55e", "HEADROOM": "#3b82f6",
    "SATURATING": "#f97316", "STALE": "#6b7280",
}


def _fmt(n, prefix="Rs ", suffix=""):
    if n is None or (isinstance(n, float) and np.isnan(n)):
        return "—"
    return f"{prefix}{n:,.0f}{suffix}"


def _pct(n):
    if n is None or (isinstance(n, float) and np.isnan(n)):
        return "—"
    sign = "+" if n >= 0 else ""
    return f"{sign}{n*100:.1f}%"


def generate_html_report(
    df_raw: pd.DataFrame,
    channel_summary: pd.DataFrame,
    df_reallocation: pd.DataFrame,
    timestamp: str,
) -> str:
    """Build and return the full HTML string."""

    channels = df_reallocation["Platform"].tolist()

    # ── Data for charts ──────────────────────────────────────────────────────
    curr_spend  = [round(df_reallocation.loc[df_reallocation["Platform"]==p, "Current Avg Daily Ads Spend (Rs)"].values[0]) for p in channels]
    rec_spend   = [round(df_reallocation.loc[df_reallocation["Platform"]==p, "Recommended Avg Daily Ads Spend (Rs)"].values[0]) for p in channels]
    troas_scores  = [round(float(df_reallocation.loc[df_reallocation["Platform"]==p, "Avg TROAS"].values[0]), 2) for p in channels]
    roas_vals   = [round(float(df_reallocation.loc[df_reallocation["Platform"]==p, "Avg ROAS"].values[0]), 2) for p in channels]
    halo_vals   = [round(float(df_reallocation.loc[df_reallocation["Platform"]==p, "Avg Halo Ratio"].values[0])*100, 1) for p in channels]

    proj_total  = [round(df_reallocation.loc[df_reallocation["Platform"]==p, "Projected Total Sales (Rs)"].values[0]) if "Projected Total Sales (Rs)" in df_reallocation.columns else 0 for p in channels]
    proj_ads    = [round(df_reallocation.loc[df_reallocation["Platform"]==p, "Projected Ads Sales (Rs)"].values[0]) if "Projected Ads Sales (Rs)" in df_reallocation.columns else 0 for p in channels]

    tot_curr  = sum(curr_spend)
    tot_rec   = sum(rec_spend)
    tot_delta = tot_rec - tot_curr
    port_troas  = round(float(df_reallocation["Avg TROAS"].mean()), 2)
    tot_proj_total = sum(proj_total)
    tot_proj_ads   = sum(proj_ads)
    tot_proj_roas  = round(tot_proj_ads / tot_rec, 2) if tot_rec > 0 else 0

    # ── Trend Data for Line Chart ────────────────────────────────────────────
    df_raw = df_raw.copy()
    if "Date" in df_raw.columns:
        df_raw["Date"] = pd.to_datetime(df_raw["Date"])
        df_raw = df_raw.sort_values("Date")
        recent_df = df_raw[df_raw["Date"] >= df_raw["Date"].max() - pd.Timedelta(days=30)]
        
        # We need a common set of dates across all platforms
        all_dates = sorted(recent_df["Date"].unique())
        trend_dates = [pd.to_datetime(d).strftime("%b %d") for d in all_dates]
        
        trend_data = {}
        for p in channels:
            # Map platform names to the raw 'Platforms' column
            p_data = recent_df[recent_df["Platforms"] == p].set_index("Date")
            # Reindex to ensure all dates are present, fill missing with None
            p_data = p_data.reindex(all_dates)
            trend_data[p] = [round(x, 2) if pd.notna(x) else None for x in p_data["Rolling TROAS"]]
    else:
        trend_dates = []
        trend_data = {p: [] for p in channels}

    # ── Channel cards HTML ───────────────────────────────────────────────────
    cards_html = ""
    for _, row in df_reallocation.iterrows():
        tier    = row["Tier"]
        status  = row["Saturation Status"]
        delta   = row["Delta (Rs)"]
        delta_p = row["Delta %"]
        is_halo = row.get("Is Halo Channel", False)
        halo_badge = '<span class="badge badge-halo">HALO</span>' if is_halo else ""
        tier_badge = f'<span class="badge" style="background:{TIER_COLOR.get(tier,"#6b7280")}">{tier}</span>'
        status_badge = f'<span class="badge" style="background:{STATUS_COLOR.get(status,"#6b7280")}">{status}</span>'
        direction = "UP" if delta > 500 else ("DOWN" if delta < -500 else "HOLD")
        arrow = {"UP": "▲", "DOWN": "▼", "HOLD": "→"}[direction]
        arrow_color = {"UP": "#22c55e", "DOWN": "#ef4444", "HOLD": "#f59e0b"}[direction]
        proj_t = row.get("Projected Total Sales (Rs)", 0)
        proj_a = row.get("Projected Ads Sales (Rs)", 0)

        cards_html += f"""
        <div class="channel-card">
          <div class="card-header">
            <span class="channel-name">{row['Platform']}</span>
            <div class="badges">{tier_badge}{status_badge}{halo_badge}</div>
          </div>
          <div class="card-metrics">
            <div class="metric"><span class="mlabel">TROAS</span><span class="mval">{row['Avg TROAS']:.2f}x</span></div>
            <div class="metric"><span class="mlabel">ROAS</span><span class="mval">{row['Avg ROAS']:.2f}x</span></div>
            <div class="metric"><span class="mlabel">Halo</span><span class="mval">{row['Avg Halo Ratio']*100:.1f}%</span></div>
          </div>
          <div class="card-spend">
            <div class="spend-row"><span>Current Ads Spend</span><strong>{_fmt(row['Current Avg Daily Ads Spend (Rs)'])}/day</strong></div>
            <div class="spend-row"><span>Recommended</span><strong style="color:{arrow_color}">{_fmt(row['Recommended Avg Daily Ads Spend (Rs)'])}/day</strong></div>
            <div class="delta-pill" style="background:{arrow_color}22;color:{arrow_color}">
              {arrow} {_pct(delta_p)} &nbsp;|&nbsp; {_fmt(abs(delta), 'Rs ')} {'increase' if delta>500 else 'reduction' if delta<-500 else 'no change'}
            </div>
            <div class="spend-row" style="margin-top:8px;font-size:12px;opacity:0.7"><span>Floor (min safe)</span><strong>{_fmt(row['Floor (Rs)'])}/day</strong></div>
          </div>
          <div class="card-proj">
            <span class="proj-label">PROJECTED (at recommended spend)</span>
            <div class="proj-row"><span>Total Sales</span><strong>{_fmt(proj_t)}/day</strong></div>
            <div class="proj-row"><span>Ads Sales</span><strong>{_fmt(proj_a)}/day</strong></div>
          </div>
          <div class="narrative">{row.get('Recommendation Narrative','')}</div>
        </div>"""

    # ── Rows for summary table ───────────────────────────────────────────────
    table_rows = ""
    for _, row in df_reallocation.iterrows():
        tc = TIER_COLOR.get(row["Tier"], "#6b7280")
        sc = STATUS_COLOR.get(row["Saturation Status"], "#6b7280")
        d  = row["Delta (Rs)"]
        dc = "#22c55e" if d > 500 else ("#ef4444" if d < -500 else "#f59e0b")
        table_rows += f"""<tr>
          <td>{row['Platform']}</td>
          <td><span class="tbadge" style="background:{tc}">{row['Tier']}</span></td>
          <td><span class="tbadge" style="background:{sc}">{row['Saturation Status']}</span></td>
          <td>{row['Avg TROAS']:.2f}x</td>
          <td>{row['Avg ROAS']:.2f}x</td>
          <td>{row['Avg Halo Ratio']*100:.1f}%</td>
          <td>{_fmt(row['Current Avg Daily Ads Spend (Rs)'])}</td>
          <td>{_fmt(row['Recommended Avg Daily Ads Spend (Rs)'])}</td>
          <td style="color:{dc};font-weight:700">{_pct(row['Delta %'])}</td>
          <td>{_fmt(row.get('Projected Total Sales (Rs)', 0))}</td>
        </tr>"""

    # ── Totals row ───────────────────────────────────────────────────────────
    delta_tot_pct = tot_delta / tot_curr if tot_curr > 0 else 0
    dc_tot = "#22c55e" if tot_delta > 0 else "#ef4444"
    table_rows += f"""<tr class="totals-row">
      <td>TOTAL</td><td></td><td></td><td>{port_troas:.2f}x</td><td></td><td></td>
      <td>{_fmt(tot_curr)}</td>
      <td>{_fmt(tot_rec)}</td>
      <td style="color:{dc_tot};font-weight:700">{_pct(delta_tot_pct)}</td>
      <td>{_fmt(tot_proj_total)}</td>
    </tr>"""

    # ── JS data ──────────────────────────────────────────────────────────────
    js_channels   = json.dumps(channels)
    js_curr       = json.dumps(curr_spend)
    js_rec        = json.dumps(rec_spend)
    js_troas        = json.dumps(troas_scores)
    js_roas       = json.dumps(roas_vals)
    js_halo       = json.dumps(halo_vals)
    js_proj_total = json.dumps(proj_total)
    js_proj_ads   = json.dumps(proj_ads)
    js_trend_dates = json.dumps(trend_dates)
    js_trend_data  = json.dumps(trend_data)

    alloc_weights = [round(float(df_reallocation.loc[df_reallocation["Platform"]==p, "Allocation Weight"].values[0]), 2) if "Allocation Weight" in df_reallocation.columns else 0 for p in channels]
    js_alloc_weights = json.dumps(alloc_weights)

    tier_colors_js = json.dumps([TIER_COLOR.get(
        df_reallocation.loc[df_reallocation["Platform"]==p, "Tier"].values[0], "#6b7280"
    ) for p in channels])
    
    status_colors_js = json.dumps([STATUS_COLOR.get(
        df_reallocation.loc[df_reallocation["Platform"]==p, "Saturation Status"].values[0], "#6b7280"
    ) for p in channels])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Channel Reallocation Report — {timestamp}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  :root {{
    --bg: #0f1117; --card: #1a1d27; --card2: #222636;
    --border: #2d3147; --text: #e2e8f0; --muted: #94a3b8;
    --green: #22c55e; --red: #ef4444; --yellow: #f59e0b;
    --blue: #3b82f6; --purple: #8b5cf6;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: var(--bg); color: var(--text); font-family: 'Segoe UI', system-ui, sans-serif; padding: 24px; }}
  h1 {{ font-size: 28px; font-weight: 700; background: linear-gradient(135deg,#3b82f6,#8b5cf6); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
  h2 {{ font-size: 18px; font-weight: 600; margin-bottom: 16px; color: var(--text); }}
  .header {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:32px; padding-bottom:20px; border-bottom:1px solid var(--border); }}
  .header-meta {{ font-size:13px; color:var(--muted); text-align:right; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; margin-bottom:32px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:20px; }}
  .kpi .label {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; margin-bottom:8px; }}
  .kpi .value {{ font-size:26px; font-weight:700; }}
  .kpi .sub {{ font-size:12px; color:var(--muted); margin-top:4px; }}
  .section {{ margin-bottom:40px; }}
  .charts-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:24px; margin-bottom:32px; }}
  .chart-card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:20px; }}
  .chart-full {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:20px; margin-bottom:24px; }}
  .cards-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:20px; margin-bottom:32px; }}
  .channel-card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:20px; display:flex; flex-direction:column; gap:14px; }}
  .card-header {{ display:flex; justify-content:space-between; align-items:flex-start; }}
  .channel-name {{ font-size:18px; font-weight:700; }}
  .badges {{ display:flex; gap:6px; flex-wrap:wrap; }}
  .badge {{ font-size:10px; font-weight:600; padding:3px 8px; border-radius:20px; letter-spacing:.05em; }}
  .badge-halo {{ background:#7c3aed22; color:#a78bfa; border:1px solid #7c3aed44; }}
  .card-metrics {{ display:grid; grid-template-columns:repeat(3,1fr); gap:8px; background:var(--card2); border-radius:8px; padding:12px; }}
  .metric {{ text-align:center; }}
  .mlabel {{ display:block; font-size:10px; color:var(--muted); margin-bottom:3px; }}
  .mval {{ font-size:18px; font-weight:700; }}
  .card-spend {{ display:flex; flex-direction:column; gap:8px; }}
  .spend-row {{ display:flex; justify-content:space-between; font-size:13px; }}
  .delta-pill {{ padding:6px 12px; border-radius:8px; font-size:12px; font-weight:600; text-align:center; }}
  .card-proj {{ background:var(--card2); border-radius:8px; padding:12px; display:flex; flex-direction:column; gap:6px; }}
  .proj-label {{ font-size:10px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; }}
  .proj-row {{ display:flex; justify-content:space-between; font-size:13px; }}
  .narrative {{ font-size:11px; color:var(--muted); line-height:1.5; border-top:1px solid var(--border); padding-top:10px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th {{ background:var(--card2); padding:10px 12px; text-align:left; font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; border-bottom:1px solid var(--border); }}
  td {{ padding:10px 12px; border-bottom:1px solid var(--border); }}
  tr:last-child td {{ border-bottom:none; }}
  tr:hover td {{ background:var(--card2); }}
  .totals-row td {{ font-weight:700; background:var(--card2); border-top:2px solid var(--border); }}
  .tbadge {{ font-size:10px; font-weight:600; padding:2px 8px; border-radius:20px; }}
  .table-wrap {{ background:var(--card); border:1px solid var(--border); border-radius:12px; overflow:auto; }}
  .note {{ font-size:12px; color:var(--muted); background:var(--card2); border-left:3px solid var(--blue); padding:12px 16px; border-radius:0 8px 8px 0; margin-top:16px; }}
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>Channel Reallocation Report</h1>
    <p style="color:var(--muted);margin-top:4px;font-size:13px">Budget optimization using TROAS (Total Sales / Ads Spend)</p>
  </div>
  <div class="header-meta">
    <div>Generated: {timestamp}</div>
    <div>Lookback: {config.REALLOCATION_LOOKBACK_DAYS}-day trailing average</div>
    <div>Target Budget: {_fmt(config.TARGET_DAILY_BUDGET)}/day</div>
  </div>
</div>

<!-- KPI Cards -->
<div class="kpi-grid">
  <div class="kpi">
    <div class="label">Current Ads Spend</div>
    <div class="value" style="color:var(--muted)">{_fmt(tot_curr)}</div>
    <div class="sub">per day (14-day avg)</div>
  </div>
  <div class="kpi">
    <div class="label">Recommended Spend</div>
    <div class="value" style="color:var(--blue)">{_fmt(tot_rec)}</div>
    <div class="sub">per day (target envelope)</div>
  </div>
  <div class="kpi">
    <div class="label">Projected Total Sales</div>
    <div class="value" style="color:var(--green)">{_fmt(tot_proj_total)}</div>
    <div class="sub">Projected ROAS: {tot_proj_roas:.2f}x</div>
  </div>
  <div class="kpi">
    <div class="label">Portfolio TROAS</div>
    <div class="value" style="color:var(--purple)">{port_troas:.2f}x</div>
    <div class="sub">Total Sales / Ads Spend avg</div>
  </div>
</div>

<!-- Charts Row 1 -->
<div class="charts-grid">
  <div class="chart-card"><h2>TROAS vs ROAS</h2><canvas id="troasChart"></canvas></div>
  <div class="chart-card"><h2>Halo Sales % by Channel</h2><canvas id="haloChart"></canvas></div>
</div>

<!-- Charts Row 2: Logic -->
<div class="chart-full">
  <h2>Allocation Weight (TROAS × Saturation Multiplier)</h2>
  <p style="color:var(--muted);font-size:12px;margin-bottom:12px">This determines how the budget pool is proportionally distributed after minimum floors are met.</p>
  <canvas id="weightChart" style="max-height:280px"></canvas>
</div>

<!-- Trend Chart -->
<div class="chart-full">
  <h2>TROAS Trend (Last 30 Days) - Saturation Signal</h2>
  <p style="color:var(--muted);font-size:12px;margin-bottom:12px">Declining trend = SATURATING (Orange). Flat/Rising = STABLE/HEADROOM (Green/Blue).</p>
  <canvas id="trendChart" style="max-height:280px"></canvas>
</div>

<!-- Charts Row 3: Budget Shift Pies -->
<div class="charts-grid">
  <div class="chart-card"><h2>Budget Share BEFORE (Total: {_fmt(tot_curr)})</h2><canvas id="pieBefore"></canvas></div>
  <div class="chart-card"><h2>Budget Share AFTER (Total: {_fmt(tot_rec)})</h2><canvas id="pieAfter"></canvas></div>
</div>

<!-- Spend Chart -->
<div class="chart-full"><h2>Current vs Recommended Ads Spend per Day</h2><canvas id="spendChart" style="max-height:280px"></canvas></div>

<!-- Projections Chart -->
<div class="chart-full"><h2>Projected Sales Breakdown per Channel (at Recommended Spend)</h2><canvas id="projChart" style="max-height:280px"></canvas></div>

<!-- Summary Table -->
<div class="section">
  <h2>Channel Summary</h2>
  <div class="table-wrap">
    <table>
      <thead><tr>
        <th>Channel</th><th>Tier</th><th>Status</th><th>TROAS</th><th>ROAS</th><th>Halo%</th>
        <th>Current/day</th><th>Recommended/day</th><th>Change</th><th>Proj Total Sales</th>
      </tr></thead>
      <tbody>{table_rows}</tbody>
    </table>
  </div>
</div>

<!-- Channel Cards -->
<div class="section">
  <h2>Channel Detail Cards</h2>
  <div class="cards-grid">{cards_html}</div>
</div>

<div class="note">
  <strong>Projection methodology:</strong> Projected Total Sales = Recommended Spend x Avg TROAS.
  Projected Ads Sales = Recommended Spend x Avg ROAS. Assumes linear scaling based on {config.REALLOCATION_LOOKBACK_DAYS}-day trailing averages.
  Saturating channels may see slightly lower real returns. Halo uplift from increased spend on Amazon/BigBasket may take 5-10 days to materialise.
</div>

<script>
const channels = {js_channels};
const currSpend = {js_curr};
const recSpend  = {js_rec};
const troasScores = {js_troas};
const roasVals  = {js_roas};
const haloVals  = {js_halo};
const projTotal = {js_proj_total};
const projAds   = {js_proj_ads};
const tierColors = {tier_colors_js};
const statusColors = {status_colors_js};
const trendDates = {js_trend_dates};
const trendData  = {js_trend_data};
const allocWeights = {js_alloc_weights};

const projHalo  = projTotal.map((t,i) => t - projAds[i]);

const GRID = {{ color: 'rgba(255,255,255,0.05)' }};
const FONT = {{ color: '#94a3b8', family: "'Segoe UI', system-ui, sans-serif" }};

// --- TROAS vs ROAS ---
new Chart(document.getElementById('troasChart'), {{
  type: 'bar',
  data: {{
    labels: channels,
    datasets: [
      {{ label: 'TROAS', data: troasScores, backgroundColor: '#3b82f688', borderColor: '#3b82f6', borderWidth: 2 }},
      {{ label: 'ROAS', data: roasVals, backgroundColor: '#f59e0b88', borderColor: '#f59e0b', borderWidth: 2 }}
    ]
  }},
  options: {{ plugins: {{ legend: {{ labels: {{ color:'#e2e8f0' }} }} }},
    scales: {{ x: {{ ticks: FONT, grid: GRID }}, y: {{ ticks: {{ ...FONT, callback: v => v+'x' }}, grid: GRID }} }} }}
}});

// --- Halo % ---
new Chart(document.getElementById('haloChart'), {{
  type: 'bar',
  data: {{ labels: channels, datasets: [{{ label: 'Halo %', data: haloVals,
    backgroundColor: channels.map((_,i) => haloVals[i] >= 50 ? '#8b5cf688' : '#6b728088'),
    borderColor:     channels.map((_,i) => haloVals[i] >= 50 ? '#8b5cf6' : '#6b7280'),
    borderWidth: 2 }}] }},
  options: {{ plugins: {{ legend: {{ labels: {{ color:'#e2e8f0' }} }} }},
    scales: {{ x: {{ ticks: FONT, grid: GRID }}, y: {{ min:0, max:100, ticks: {{ ...FONT, callback: v => v+'%' }}, grid: GRID }} }} }}
}});

// --- Trend Chart ---
const trendDatasets = channels.map((p, i) => ({{
  label: p,
  data: trendData[p],
  borderColor: statusColors[i],
  backgroundColor: statusColors[i] + '22',
  borderWidth: 2,
  tension: 0.3,
  pointRadius: 0,
  pointHitRadius: 10
}}));

new Chart(document.getElementById('trendChart'), {{
  type: 'line',
  data: {{
    labels: trendDates,
    datasets: trendDatasets
  }},
  options: {{
    interaction: {{ mode: 'index', intersect: false }},
    plugins: {{ legend: {{ labels: {{ color:'#e2e8f0' }} }} }},
    scales: {{ x: {{ ticks: FONT, grid: GRID }}, y: {{ ticks: {{ ...FONT, callback: v => v+'x' }}, grid: GRID }} }}
  }}
}});

// --- Allocation Weight ---
new Chart(document.getElementById('weightChart'), {{
  type: 'bar',
  data: {{
    labels: channels,
    datasets: [{{
      label: 'Allocation Weight',
      data: allocWeights,
      backgroundColor: '#8b5cf688',
      borderColor: '#8b5cf6',
      borderWidth: 2
    }}]
  }},
  options: {{
    plugins: {{ legend: {{ labels: {{ color:'#e2e8f0' }} }} }},
    scales: {{ x: {{ ticks: FONT, grid: GRID }}, y: {{ ticks: FONT, grid: GRID }} }}
  }}
}});

// --- Budget Share BEFORE ---
const pieOptions = {{
  plugins: {{
    legend: {{ position: 'right', labels: {{ color:'#e2e8f0' }} }},
    tooltip: {{ callbacks: {{ label: function(context) {{
      let label = context.label || '';
      let val = context.raw || 0;
      let total = context.chart._metasets[context.datasetIndex].total;
      let pct = Math.round((val/total)*100);
      return label + ': Rs ' + val.toLocaleString('en-IN') + ' (' + pct + '%)';
    }} }} }}
  }},
  cutout: '60%'
}};
const pieColors = ['#3b82f6', '#f59e0b', '#22c55e', '#ef4444', '#8b5cf6'];

new Chart(document.getElementById('pieBefore'), {{
  type: 'doughnut',
  data: {{
    labels: channels,
    datasets: [{{ data: currSpend, backgroundColor: pieColors, borderColor: var_bg = '#0f1117', borderWidth: 2 }}]
  }},
  options: pieOptions
}});

// --- Budget Share AFTER ---
new Chart(document.getElementById('pieAfter'), {{
  type: 'doughnut',
  data: {{
    labels: channels,
    datasets: [{{ data: recSpend, backgroundColor: pieColors, borderColor: var_bg = '#0f1117', borderWidth: 2 }}]
  }},
  options: pieOptions
}});

// --- Spend Before vs After ---
new Chart(document.getElementById('spendChart'), {{
  type: 'bar',
  data: {{
    labels: channels,
    datasets: [
      {{ label: 'Current Ads Spend', data: currSpend, backgroundColor: '#64748b88', borderColor:'#64748b', borderWidth:2 }},
      {{ label: 'Recommended Ads Spend', data: recSpend, backgroundColor: tierColors.map(c=>c+'88'), borderColor: tierColors, borderWidth:2 }}
    ]
  }},
  options: {{
    plugins: {{ legend: {{ labels: {{ color:'#e2e8f0' }} }} }},
    scales: {{ x: {{ ticks: FONT, grid: GRID }}, y: {{ ticks: {{ ...FONT, callback: v => 'Rs '+v.toLocaleString('en-IN') }}, grid: GRID }} }}
  }}
}});

// --- Projections Stacked ---
new Chart(document.getElementById('projChart'), {{
  type: 'bar',
  data: {{
    labels: channels,
    datasets: [
      {{ label: 'Projected Ads Sales', data: projAds, backgroundColor: '#3b82f6bb', stack:'proj' }},
      {{ label: 'Projected Halo Sales', data: projHalo, backgroundColor: '#8b5cf6bb', stack:'proj' }}
    ]
  }},
  options: {{
    plugins: {{ legend: {{ labels: {{ color:'#e2e8f0' }} }} }},
    scales: {{
      x: {{ stacked:true, ticks: FONT, grid: GRID }},
      y: {{ stacked:true, ticks: {{ ...FONT, callback: v => 'Rs '+v.toLocaleString('en-IN') }}, grid: GRID }}
    }}
  }}
}});
</script>
</body>
</html>"""
    return html


def save_html_report(
    df_raw: pd.DataFrame,
    channel_summary: pd.DataFrame,
    df_reallocation: pd.DataFrame,
    timestamp: str,
) -> str:
    html = generate_html_report(df_raw, channel_summary, df_reallocation, timestamp)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    path = os.path.join(config.OUTPUT_DIR, f"Channel_Reallocation_{timestamp}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
