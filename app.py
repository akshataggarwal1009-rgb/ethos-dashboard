"""
AI Calling Pilot Dashboard — Ethos Life Insurance
===================================================
Run:  streamlit run app.py
CSVs expected in same directory:
  - ai_evaluation.csv
  - ai_team_mode_detail.csv
  - variance_analysis.csv
  - sales_funnel_master.csv   (human-only baseline, from Part 1)

Place .streamlit/config.toml alongside for persistent theme.

Assumptions:
  - ai_evaluation.csv has duplicate 'total_cost' cols from the merge
    (total_cost_x and total_cost_y). We use total_cost_x as the canonical cost.
  - All rep-month counts are already filtered to ramped reps.
  - AI cost is fully captured in the 'ai_cost' column.
  - Revenue = premium × 1.5 (150% first-year commission proxy).
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="AI Calling Pilot · Ethos Life",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# BRAND TOKENS
# ─────────────────────────────────────────────────────────────────────────────

ETHOS_GREEN  = "#00C9A7"
ETHOS_DARK   = "#0B3B2D"
ETHOS_MID    = "#145A48"
ETHOS_CREAM  = "#F7F5F0"
ETHOS_SLATE  = "#2D3436"
ETHOS_RED    = "#E74C3C"

MODE_COLORS = {
    "human_only":  "#5B8DEF",
    "ai_assisted": "#F5A623",
    "full_ai_bot": "#00C9A7",
}
MODE_ORDER  = ["human_only", "ai_assisted", "full_ai_bot"]
MODE_LABELS = {
    "human_only":  "Human Only",
    "ai_assisted": "AI-Assisted",
    "full_ai_bot": "Full AI Bot",
}

# SVG icons for metric cards
ICON_DOLLAR = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00C9A7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>'
ICON_TARGET = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00C9A7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>'
ICON_USERS  = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00C9A7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
ICON_TREND  = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00C9A7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>'
ICON_PHONE  = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00C9A7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/></svg>'


# ─────────────────────────────────────────────────────────────────────────────
# CSS — EXECUTIVE POLISH
# ─────────────────────────────────────────────────────────────────────────────

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,500;0,9..40,700;1,9..40,400&family=Fraunces:ital,opsz,wght@0,9..144,600;0,9..144,800;1,9..144,400&display=swap');

/* ── Reset & Global ── */
.stApp {{
    background: {ETHOS_CREAM};
    font-family: 'DM Sans', sans-serif;
    color: {ETHOS_SLATE};
}}
h1, h2, h3 {{
    font-family: 'Fraunces', serif !important;
    color: {ETHOS_DARK} !important;
}}
.stApp > header {{ background: transparent; }}

/* ── Animated Hero ── */
@keyframes hero-glow {{
    0%   {{ box-shadow: 0 8px 40px rgba(0,201,167,0.15); }}
    50%  {{ box-shadow: 0 12px 60px rgba(0,201,167,0.30); }}
    100% {{ box-shadow: 0 8px 40px rgba(0,201,167,0.15); }}
}}
@keyframes float-orb {{
    0%   {{ transform: translate(0, 0) scale(1); }}
    50%  {{ transform: translate(-15px, 10px) scale(1.05); }}
    100% {{ transform: translate(0, 0) scale(1); }}
}}

.hero {{
    background: linear-gradient(135deg, {ETHOS_DARK} 0%, {ETHOS_MID} 55%, {ETHOS_GREEN} 100%);
    border-radius: 20px;
    padding: 2.8rem 3rem;
    margin-bottom: 2.2rem;
    position: relative;
    overflow: hidden;
    animation: hero-glow 4s ease-in-out infinite;
}}
.hero::before {{
    content: '';
    position: absolute;
    top: -60%; right: -15%;
    width: 500px; height: 500px;
    background: radial-gradient(circle, rgba(0,201,167,0.12) 0%, transparent 65%);
    border-radius: 50%;
    animation: float-orb 8s ease-in-out infinite;
    pointer-events: none;
}}
.hero::after {{
    content: '';
    position: absolute;
    bottom: -40%; left: 10%;
    width: 350px; height: 350px;
    background: radial-gradient(circle, rgba(91,141,239,0.08) 0%, transparent 65%);
    border-radius: 50%;
    animation: float-orb 6s ease-in-out infinite reverse;
    pointer-events: none;
}}
.hero h1 {{
    color: white !important;
    font-size: 2.4rem;
    margin: 0 0 0.5rem 0;
    letter-spacing: -0.5px;
    position: relative; z-index: 1;
}}
.hero p {{
    color: rgba(255,255,255,0.85);
    font-size: 1.05rem;
    margin: 0;
    position: relative; z-index: 1;
}}
.hero .badge {{
    display: inline-block;
    background: rgba(0,201,167,0.2);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(0,201,167,0.4);
    color: {ETHOS_GREEN};
    font-weight: 700;
    font-size: 0.72rem;
    padding: 5px 14px;
    border-radius: 20px;
    margin-bottom: 0.9rem;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    position: relative; z-index: 1;
}}

/* ── Glassmorphism Metric Cards ── */
@keyframes card-in {{
    from {{ opacity: 0; transform: translateY(12px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
}}

.metric-card {{
    background: rgba(255,255,255,0.72);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.6);
    border-radius: 16px;
    padding: 1.3rem 1.5rem;
    box-shadow: 0 4px 24px rgba(0,0,0,0.04), 0 1px 3px rgba(0,0,0,0.03);
    transition: transform 0.25s ease, box-shadow 0.25s ease;
    animation: card-in 0.5s ease forwards;
}}
.metric-card:hover {{
    transform: translateY(-3px);
    box-shadow: 0 8px 32px rgba(0,201,167,0.12), 0 2px 8px rgba(0,0,0,0.06);
}}
.metric-card .icon-row {{
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
}}
.metric-card .label {{
    font-size: 0.72rem;
    color: #777;
    text-transform: uppercase;
    letter-spacing: 0.9px;
}}
.metric-card .value {{
    font-family: 'Fraunces', serif;
    font-size: 1.7rem;
    font-weight: 700;
    color: {ETHOS_DARK};
    line-height: 1.2;
}}
.metric-card .delta {{
    font-size: 0.8rem;
    margin-top: 4px;
    color: #999;
}}

/* ── Section Dividers ── */
.section-divider {{
    border: none;
    height: 3px;
    background: linear-gradient(90deg, {ETHOS_GREEN} 0%, transparent 80%);
    margin: 2.8rem 0 1.6rem 0;
    opacity: 0.4;
    border-radius: 2px;
}}
.section-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 32px; height: 32px;
    background: {ETHOS_GREEN};
    color: {ETHOS_DARK};
    font-family: 'Fraunces', serif;
    font-weight: 800;
    font-size: 0.85rem;
    border-radius: 50%;
    margin-right: 10px;
    vertical-align: middle;
}}

/* ── Narrative Box ── */
.narrative-box {{
    background: rgba(255,255,255,0.85);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(0,201,167,0.15);
    border-radius: 18px;
    padding: 2.2rem 2.8rem;
    box-shadow: 0 4px 30px rgba(0,0,0,0.04);
    margin: 1rem 0;
    border-top: 4px solid {ETHOS_GREEN};
    line-height: 1.75;
}}
.narrative-box h3 {{
    margin-top: 1.8rem;
    font-size: 1.25rem;
}}
.narrative-box h3:first-child {{ margin-top: 0; }}
.narrative-box ul {{ padding-left: 1.2rem; }}
.narrative-box li {{ margin-bottom: 0.6rem; }}

/* ── Chart Containers ── */
.stPlotlyChart {{
    background: rgba(255,255,255,0.5) !important;
    border-radius: 14px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.03);
    padding: 4px;
}}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {{ gap: 0.5rem; }}
.stTabs [data-baseweb="tab"] {{
    border-radius: 10px 10px 0 0;
    font-weight: 600;
    font-size: 0.88rem;
}}

/* ── Footer ── */
.footer {{
    text-align: center;
    padding: 2.5rem 0 1.2rem;
    font-size: 0.78rem;
    color: #AAA;
    letter-spacing: 0.5px;
}}

/* ── Hide Streamlit defaults ── */
#MainMenu, footer, .stDeployButton {{ display: none; }}

/* ── Mobile ── */
@media (max-width: 768px) {{
    .hero {{ padding: 1.8rem 1.5rem; }}
    .hero h1 {{ font-size: 1.6rem; }}
    .metric-card .value {{ font-size: 1.3rem; }}
    .narrative-box {{ padding: 1.4rem 1.2rem; }}
}}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PLOTLY DARK THEME — Ethos branded, white text on dark green
# ─────────────────────────────────────────────────────────────────────────────

CHART_DARK_BG = "rgba(11,59,45,0.92)"
CHART_PLOT_BG = "rgba(11,59,45,0.75)"
CHART_TEXT    = "#FFFFFF"
CHART_GRID    = "rgba(255,255,255,0.10)"
CHART_AXIS    = "rgba(255,255,255,0.25)"

PLOTLY_LAYOUT = dict(
    paper_bgcolor=CHART_DARK_BG,
    plot_bgcolor=CHART_PLOT_BG,
    font=dict(family="DM Sans, sans-serif", color=CHART_TEXT, size=12),
    title_font=dict(family="DM Sans, sans-serif", color="#FFFFFF", size=15, weight=700),
    margin=dict(l=55, r=25, t=65, b=55),
    hoverlabel=dict(
        bgcolor=ETHOS_DARK,
        font_size=12,
        font_color="#FFFFFF",
        bordercolor=ETHOS_GREEN,
    ),
    legend=dict(
        bgcolor="rgba(11,59,45,0.90)",
        bordercolor="rgba(255,255,255,0.3)",
        borderwidth=1,
        font=dict(color="#FFFFFF", size=11, family="DM Sans, sans-serif"),
    ),
    xaxis=dict(
        tickfont=dict(color="rgba(255,255,255,0.85)", size=11),
        title_font=dict(color="rgba(255,255,255,0.65)", size=12),
        gridcolor=CHART_GRID,
        linecolor=CHART_AXIS,
        linewidth=1,
        zerolinecolor=CHART_AXIS,
    ),
    yaxis=dict(
        tickfont=dict(color="rgba(255,255,255,0.85)", size=11),
        title_font=dict(color="rgba(255,255,255,0.65)", size=12),
        gridcolor=CHART_GRID,
        linecolor=CHART_AXIS,
        linewidth=1,
        zerolinecolor="rgba(255,255,255,0.20)",
        zerolinewidth=1,
    ),
)


def apply_theme(fig):
    """Apply dark Ethos theme to any Plotly figure. Call on EVERY fig."""
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_traces(
        textfont=dict(color="#FFFFFF", size=11, family="DM Sans, sans-serif"),
        selector=dict(type="bar"),
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# DATA
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data
def load_data():
    ae = pd.read_csv("ai_evaluation.csv")
    if "total_cost_x" in ae.columns:
        ae["total_cost"] = ae["total_cost_x"]
        ae.drop(columns=[c for c in ae.columns if c.endswith("_x") or c.endswith("_y")],
                errors="ignore", inplace=True)
    if "total_cost" not in ae.columns:
        ae["total_cost"] = ae.get("human_cost", 0) + ae.get("ai_cost", 0)
    if "gross_margin" not in ae.columns:
        ae["gross_margin"] = ae.get("revenue (prem*1.5)", ae["total_premium"] * 1.5) - ae["total_cost"]
    if "margin_per_lead" not in ae.columns:
        ae["margin_per_lead"] = ae["gross_margin"] / ae["total_leads"].replace(0, 1)

    td = pd.read_csv("ai_team_mode_detail.csv")
    va = pd.read_csv("variance_analysis.csv")
    try:
        sf = pd.read_csv("sales_funnel_master.csv")
    except FileNotFoundError:
        sf = None
    return ae, td, va, sf


ae, td, va, sf = load_data()


def mode_label(m):
    return MODE_LABELS.get(m, m)


# ─────────────────────────────────────────────────────────────────────────────
# HERO
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero">
    <div class="badge">Strategy &amp; Operations · Confidential</div>
    <h1>AI Calling Pilot — Evaluation Dashboard</h1>
    <p>Comparing <b>human-only</b>, <b>AI-assisted</b>, and <b>full AI bot</b> calling modes
    across 483 ramped rep-months · 4 teams · Jan–Dec 2024</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# TOP-LINE METRICS
# ─────────────────────────────────────────────────────────────────────────────

baseline  = ae[ae["mode"] == "human_only"].iloc[0]
ai_assist = ae[ae["mode"] == "ai_assisted"].iloc[0] if "ai_assisted" in ae["mode"].values else None
full_bot  = ae[ae["mode"] == "full_ai_bot"].iloc[0] if "full_ai_bot" in ae["mode"].values else None
best_mode = ae.loc[ae["margin_per_lead"].idxmax()]

metrics_config = [
    (ICON_TARGET, "Best Margin / Lead",
     f"${best_mode['margin_per_lead']:,.0f}",
     mode_label(best_mode["mode"])),
    (ICON_DOLLAR, "Human Premium/Mo",
     f"${baseline['premium_per_rep_month']:,.0f}",
     "Baseline"),
    (ICON_PHONE, "AI-Assisted Premium/Mo",
     f"${ai_assist['premium_per_rep_month']:,.0f}" if ai_assist is not None else "N/A",
     f"{(ai_assist['premium_per_rep_month']/baseline['premium_per_rep_month']-1)*100:+.1f}% vs baseline"
     if ai_assist is not None else ""),
    (ICON_TREND, "Full Bot Premium/Mo",
     f"${full_bot['premium_per_rep_month']:,.0f}" if full_bot is not None else "N/A",
     f"{(full_bot['premium_per_rep_month']/baseline['premium_per_rep_month']-1)*100:+.1f}% vs baseline"
     if full_bot is not None else ""),
    (ICON_USERS, "Total Rep-Months",
     f"{int(ae['rep_months'].sum())}",
     "Across all modes"),
]

cols = st.columns(5)
for col, (icon, label, value, sub) in zip(cols, metrics_config):
    col.markdown(f"""
    <div class="metric-card">
        <div class="icon-row">{icon}<span class="label">{label}</span></div>
        <div class="value">{value}</div>
        <div class="delta">{sub}</div>
    </div>
    """, unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Performance by Calling Mode
# ═════════════════════════════════════════════════════════════════════════════

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="section-num">1</span> **Performance by Calling Mode**',
            unsafe_allow_html=True)
st.markdown("## ")

ae_sorted = ae.set_index("mode").reindex(MODE_ORDER).reset_index()
ae_sorted["mode_label"] = ae_sorted["mode"].map(MODE_LABELS)

tab1, tab2 = st.tabs(["📊 Charts", "📋 Data Table"])

with tab1:
    c1, c2, c3 = st.columns(3)

    with c1:
        fig = px.bar(ae_sorted, x="mode_label", y="premium_per_rep_month",
                     color="mode", color_discrete_map=MODE_COLORS,
                     text=ae_sorted["premium_per_rep_month"].apply(lambda v: f"${v:,.0f}"),
                     title="Premium per Rep per Month")
        fig.update_traces(textposition="outside", showlegend=False)
        apply_theme(fig)
        fig.update_layout(yaxis_title="$", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig = px.bar(ae_sorted, x="mode_label", y="cost_per_policy",
                     color="mode", color_discrete_map=MODE_COLORS,
                     text=ae_sorted["cost_per_policy"].apply(lambda v: f"${v:,.0f}"),
                     title="Cost per Policy")
        fig.update_traces(textposition="outside", showlegend=False)
        apply_theme(fig)
        fig.update_layout(yaxis_title="$", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

    with c3:
        fig = px.bar(ae_sorted, x="mode_label", y="margin_per_lead",
                     color="mode", color_discrete_map=MODE_COLORS,
                     text=ae_sorted["margin_per_lead"].apply(lambda v: f"${v:,.2f}"),
                     title="Margin per Lead")
        fig.update_traces(textposition="outside", showlegend=False)
        apply_theme(fig)
        fig.update_layout(yaxis_title="$", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

    c4, c5 = st.columns(2)
    with c4:
        pol_per_rm = ae_sorted["total_policies"] / ae_sorted["rep_months"]
        fig = px.bar(ae_sorted, x="mode_label", y=pol_per_rm,
                     color="mode", color_discrete_map=MODE_COLORS,
                     text=pol_per_rm.apply(lambda v: f"{v:.1f}"),
                     title="Policies Bound per Rep-Month")
        fig.update_traces(textposition="outside", showlegend=False)
        apply_theme(fig)
        fig.update_layout(yaxis_title="Policies", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

    with c5:
        close_rate = ae_sorted["total_policies"] / ae_sorted["total_leads"]
        fig = px.bar(ae_sorted, x="mode_label", y=close_rate,
                     color="mode", color_discrete_map=MODE_COLORS,
                     text=close_rate.apply(lambda v: f"{v:.1%}"),
                     title="Overall Close Rate")
        fig.update_traces(textposition="outside", showlegend=False)
        apply_theme(fig)
        fig.update_layout(yaxis_title="Close Rate", xaxis_title="",
                          yaxis_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    display_cols = ["mode", "rep_months", "total_leads", "total_policies",
                    "total_premium", "premium_per_rep_month", "cost_per_policy",
                    "margin_per_lead", "roi_pct"]
    available = [c for c in display_cols if c in ae.columns]
    st.dataframe(
        ae[available].style.format({
            "total_premium": "${:,.0f}", "premium_per_rep_month": "${:,.0f}",
            "cost_per_policy": "${:,.0f}", "margin_per_lead": "${:,.2f}",
            "roi_pct": "{:.1f}%",
        }),
        use_container_width=True, hide_index=True,
    )


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Team-Level AI Impact
# ═════════════════════════════════════════════════════════════════════════════

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="section-num">2</span> **Team-Level AI Impact**',
            unsafe_allow_html=True)
st.markdown("## ")

td["mode_label"] = td["calling_mode"].map(MODE_LABELS)
teams = sorted(td["team"].unique())

tab_tc, tab_td = st.tabs(["📊 Charts", "📋 Data Table"])

with tab_tc:
    fig = px.bar(td, x="team", y="avg_total_premium", color="calling_mode",
                 color_discrete_map=MODE_COLORS, barmode="group",
                 text=td["avg_total_premium"].apply(lambda v: f"${v:,.0f}"),
                 title="Average Total Premium per Rep-Month by Team & Mode")
    fig.update_traces(textposition="outside", textfont_size=10)
    apply_theme(fig)
    fig.update_layout(xaxis_title="", yaxis_title="Premium ($)", legend_title="Calling Mode")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    with c1:
        fig = px.bar(td, x="team", y="avg_total_close_rate", color="calling_mode",
                     color_discrete_map=MODE_COLORS, barmode="group",
                     text=td["avg_total_close_rate"].apply(lambda v: f"{v:.1%}"),
                     title="Close Rate by Team & Mode")
        fig.update_traces(textposition="outside", textfont_size=10)
        apply_theme(fig)
        fig.update_layout(xaxis_title="", yaxis_title="Close Rate",
                          yaxis_tickformat=".0%", legend_title="")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig = px.bar(td, x="team", y="avg_connect_rate", color="calling_mode",
                     color_discrete_map=MODE_COLORS, barmode="group",
                     text=td["avg_connect_rate"].apply(lambda v: f"{v:.1%}"),
                     title="Connect Rate by Team & Mode")
        fig.update_traces(textposition="outside", textfont_size=10)
        apply_theme(fig)
        fig.update_layout(xaxis_title="", yaxis_title="Connect Rate",
                          yaxis_tickformat=".0%", legend_title="")
        st.plotly_chart(fig, use_container_width=True)

    # Lift table
    st.markdown("#### Pre → Post AI Lift by Team")
    lift_rows = []
    for team in teams:
        td_team = td[td["team"] == team]
        h_row = td_team[td_team["calling_mode"] == "human_only"]
        if len(h_row) == 0:
            continue
        h = h_row.iloc[0]
        for _, r in td_team[td_team["calling_mode"] != "human_only"].iterrows():
            lift_rows.append({
                "Team": team.title(),
                "AI Mode": mode_label(r["calling_mode"]),
                "Premium Lift": f"{(r['avg_total_premium']/h['avg_total_premium']-1):+.1%}",
                "Close Rate Δ": f"{(r['avg_total_close_rate']-h['avg_total_close_rate'])*100:+.1f}pp",
                "Policy Lift": f"{(r['avg_total_policies']/h['avg_total_policies']-1):+.1%}",
            })
    if lift_rows:
        st.dataframe(pd.DataFrame(lift_rows), use_container_width=True, hide_index=True)

with tab_td:
    st.dataframe(
        td.style.format({
            "avg_total_premium": "${:,.0f}", "avg_total_policies": "{:.1f}",
            "avg_total_close_rate": "{:.1%}", "avg_connect_rate": "{:.1%}",
            "avg_premium_per_policy": "${:,.0f}",
        }),
        use_container_width=True, hide_index=True,
    )


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 3 — AI Impact by Experience Level
# ═════════════════════════════════════════════════════════════════════════════

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="section-num">3</span> **AI Impact by Experience Level**',
            unsafe_allow_html=True)
st.markdown("## ")

exp_mode_data = pd.DataFrame([
    {"experience": "0-6mo",   "calling_mode": "human_only",  "avg_premium": 1305.79, "avg_close_rate": 0.098, "avg_policies": 8.79},
    {"experience": "0-6mo",   "calling_mode": "ai_assisted", "avg_premium": 1515.62, "avg_close_rate": 0.088, "avg_policies": 9.77},
    {"experience": "0-6mo",   "calling_mode": "full_ai_bot", "avg_premium": 1641.00, "avg_close_rate": 0.091, "avg_policies": 12.18},
    {"experience": "7-12mo",  "calling_mode": "human_only",  "avg_premium": 2286.63, "avg_close_rate": 0.160, "avg_policies": 14.86},
    {"experience": "7-12mo",  "calling_mode": "ai_assisted", "avg_premium": 2855.61, "avg_close_rate": 0.176, "avg_policies": 18.72},
    {"experience": "7-12mo",  "calling_mode": "full_ai_bot", "avg_premium": 3541.33, "avg_close_rate": 0.200, "avg_policies": 24.89},
    {"experience": "13-24mo", "calling_mode": "human_only",  "avg_premium": 3861.42, "avg_close_rate": 0.276, "avg_policies": 25.07},
    {"experience": "13-24mo", "calling_mode": "ai_assisted", "avg_premium": 3185.80, "avg_close_rate": 0.202, "avg_policies": 21.37},
    {"experience": "13-24mo", "calling_mode": "full_ai_bot", "avg_premium": 2883.41, "avg_close_rate": 0.163, "avg_policies": 20.29},
    {"experience": "24mo+",   "calling_mode": "human_only",  "avg_premium": 4756.16, "avg_close_rate": 0.341, "avg_policies": 31.14},
    {"experience": "24mo+",   "calling_mode": "ai_assisted", "avg_premium": 4691.74, "avg_close_rate": 0.284, "avg_policies": 30.62},
    {"experience": "24mo+",   "calling_mode": "full_ai_bot", "avg_premium": 3583.73, "avg_close_rate": 0.206, "avg_policies": 24.91},
])

c1, c2 = st.columns(2)

with c1:
    fig = px.bar(exp_mode_data, x="experience", y="avg_premium", color="calling_mode",
                 color_discrete_map=MODE_COLORS, barmode="group",
                 text=exp_mode_data["avg_premium"].apply(lambda v: f"${v:,.0f}"),
                 title="Premium per Rep-Month by Experience & Mode",
                 category_orders={"experience": ["0-6mo", "7-12mo", "13-24mo", "24mo+"]})
    fig.update_traces(textposition="outside", textfont_size=9)
    apply_theme(fig)
    fig.update_layout(xaxis_title="Tenure Bucket", yaxis_title="$", legend_title="")
    st.plotly_chart(fig, use_container_width=True)

with c2:
    fig = px.bar(exp_mode_data, x="experience", y="avg_close_rate", color="calling_mode",
                 color_discrete_map=MODE_COLORS, barmode="group",
                 text=exp_mode_data["avg_close_rate"].apply(lambda v: f"{v:.1%}"),
                 title="Close Rate by Experience & Mode",
                 category_orders={"experience": ["0-6mo", "7-12mo", "13-24mo", "24mo+"]})
    fig.update_traces(textposition="outside", textfont_size=9)
    apply_theme(fig)
    fig.update_layout(xaxis_title="Tenure Bucket", yaxis_title="Close Rate",
                      yaxis_tickformat=".0%", legend_title="")
    st.plotly_chart(fig, use_container_width=True)

# Heatmap
st.markdown("#### Premium Lift vs Human Baseline by Experience")
lift_data = []
for exp in ["0-6mo", "7-12mo", "13-24mo", "24mo+"]:
    h = exp_mode_data[(exp_mode_data["experience"] == exp) &
                      (exp_mode_data["calling_mode"] == "human_only")]
    if len(h) == 0:
        continue
    hp = h.iloc[0]["avg_premium"]
    for m in ["ai_assisted", "full_ai_bot"]:
        a = exp_mode_data[(exp_mode_data["experience"] == exp) &
                          (exp_mode_data["calling_mode"] == m)]
        if len(a) > 0:
            lift_data.append({"Experience": exp, "Mode": mode_label(m),
                              "Lift %": (a.iloc[0]["avg_premium"] / hp - 1) * 100})

if lift_data:
    ldf = pd.DataFrame(lift_data)
    pivot = ldf.pivot(index="Mode", columns="Experience", values="Lift %").reindex(
        columns=["0-6mo", "7-12mo", "13-24mo", "24mo+"])
    fig = px.imshow(pivot, text_auto=".1f",
                    color_continuous_scale=["#E74C3C", "#1A4A3A", "#00C9A7"],
                    aspect="auto",
                    title="Premium Lift (%) — Green = AI Outperforms, Red = Underperforms",
                    zmin=-30, zmax=60)
    fig.update_layout(
        paper_bgcolor=CHART_DARK_BG, plot_bgcolor=CHART_DARK_BG,
        font=dict(family="DM Sans", color="#FFFFFF", size=12),
        title_font=dict(color="#FFFFFF", size=15),
        coloraxis_colorbar=dict(title="%", tickfont=dict(color="#FFFFFF"),
                                title_font=dict(color="#FFFFFF")),
        height=280, margin=dict(l=55, r=25, t=65, b=55),
        xaxis=dict(tickfont=dict(color="rgba(255,255,255,0.85)", size=12)),
        yaxis=dict(tickfont=dict(color="rgba(255,255,255,0.85)", size=12)),
    )
    fig.update_traces(textfont=dict(color="#FFFFFF", size=13))
    st.plotly_chart(fig, use_container_width=True)

st.info("💡 **Key pattern**: AI modes boost junior reps (0-12mo) by **+16% to +55%** in premium, "
        "but **hurt** experienced reps (13-24mo, 24mo+) by **-1% to -25%**. "
        "The AI replaces human effort that experienced reps were already doing well.")


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 4 — Economics & ROI
# ═════════════════════════════════════════════════════════════════════════════

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="section-num">4</span> **Economics & ROI**',
            unsafe_allow_html=True)
st.markdown("## ")

st.caption("Revenue = Monthly Premium × 1.5 (first-year commission proxy) · "
           "Human cost = $6,500/rep/month · AI cost = $0.08/min × 2 min/call")

tab_ec, tab_et = st.tabs(["📊 Charts", "📋 Full Table"])

with tab_ec:
    c1, c2 = st.columns(2)

    with c1:
        fig = go.Figure()
        for mode in MODE_ORDER:
            row = ae[ae["mode"] == mode].iloc[0]
            rev = row.get("revenue_per_lead",
                          row["total_premium"] * 1.5 / max(row["total_leads"], 1))
            cost = row.get("cost_per_lead",
                           row["total_cost"] / max(row["total_leads"], 1))
            margin = row["margin_per_lead"]
            fig.add_trace(go.Bar(
                name=mode_label(mode),
                x=["Revenue/Lead", "Cost/Lead", "Margin/Lead"],
                y=[rev, cost, margin],
                marker_color=MODE_COLORS[mode],
                text=[f"${rev:.0f}", f"${cost:.0f}", f"${margin:.2f}"],
                textposition="outside",
            ))
        apply_theme(fig)
        fig.update_layout(barmode="group", title="Unit Economics per Lead",
                          yaxis_title="$", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        roi = ae_sorted[["mode_label", "roi_pct"]].copy()
        fig = px.bar(roi, x="mode_label", y="roi_pct",
                     color=ae_sorted["mode"], color_discrete_map=MODE_COLORS,
                     text=roi["roi_pct"].apply(lambda v: f"{v:.1f}%"),
                     title="ROI by Mode (Negative = Cost Exceeds Revenue)")
        fig.update_traces(textposition="outside", showlegend=False)
        apply_theme(fig)
        fig.update_layout(yaxis_title="ROI %", xaxis_title="")
        fig.add_hline(y=0, line_dash="dash", line_color="rgba(255,255,255,0.35)")
        st.plotly_chart(fig, use_container_width=True)

with tab_et:
    econ = ae[["mode", "rep_months", "total_leads", "total_policies",
               "total_premium", "total_cost", "gross_margin",
               "margin_per_lead", "cost_per_policy", "roi_pct"]].copy()
    econ.columns = ["Mode", "Rep-Months", "Leads", "Policies", "Premium",
                    "Total Cost", "Gross Margin", "Margin/Lead", "Cost/Policy", "ROI %"]
    st.dataframe(
        econ.style.format({
            "Premium": "${:,.0f}", "Total Cost": "${:,.0f}", "Gross Margin": "${:,.0f}",
            "Margin/Lead": "${:,.2f}", "Cost/Policy": "${:,.0f}", "ROI %": "{:.1f}%",
        }),
        use_container_width=True, hide_index=True,
    )
    st.warning("⚠️ **All modes are margin-negative** at the 150% commission proxy. This is "
               "typical for DTC life insurance in year 1 — customer LTV covers acquisition cost "
               "over 5-10 year policy duration. The key comparison is *relative* margin per lead.")


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 5 — Funnel Comparison
# ═════════════════════════════════════════════════════════════════════════════

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="section-num">5</span> **Funnel Comparison by Mode**',
            unsafe_allow_html=True)
st.markdown("## ")

funnel = pd.DataFrame([
    {"mode": "human_only",  "stage": "Leads",      "pct": 100.0},
    {"mode": "human_only",  "stage": "Calls Made",  "pct": 258.9},
    {"mode": "human_only",  "stage": "Connected",   "pct": 120.1},
    {"mode": "human_only",  "stage": "Quotes",      "pct": 57.3},
    {"mode": "human_only",  "stage": "Apps Start",  "pct": 40.3},
    {"mode": "human_only",  "stage": "Apps Done",   "pct": 31.0},
    {"mode": "human_only",  "stage": "Bound",       "pct": 26.5},
    {"mode": "ai_assisted", "stage": "Leads",      "pct": 100.0},
    {"mode": "ai_assisted", "stage": "Calls Made",  "pct": 140.3},
    {"mode": "ai_assisted", "stage": "Connected",   "pct": 73.3},
    {"mode": "ai_assisted", "stage": "Quotes",      "pct": 48.2},
    {"mode": "ai_assisted", "stage": "Apps Start",  "pct": 32.1},
    {"mode": "ai_assisted", "stage": "Apps Done",   "pct": 24.8},
    {"mode": "ai_assisted", "stage": "Bound",       "pct": 21.6},
    {"mode": "full_ai_bot", "stage": "Leads",      "pct": 100.0},
    {"mode": "full_ai_bot", "stage": "Calls Made",  "pct": 104.6},
    {"mode": "full_ai_bot", "stage": "Connected",   "pct": 51.2},
    {"mode": "full_ai_bot", "stage": "Quotes",      "pct": 27.2},
    {"mode": "full_ai_bot", "stage": "Apps Start",  "pct": 18.4},
    {"mode": "full_ai_bot", "stage": "Apps Done",   "pct": 14.3},
    {"mode": "full_ai_bot", "stage": "Bound",       "pct": 17.0},
])

stages = ["Leads", "Calls Made", "Connected", "Quotes", "Apps Start", "Apps Done", "Bound"]

fig = px.bar(funnel, x="stage", y="pct", color="mode",
             color_discrete_map=MODE_COLORS, barmode="group",
             category_orders={"stage": stages},
             title="Human-Channel Funnel (% of Leads Assigned)",
             text=funnel["pct"].apply(lambda v: f"{v:.0f}%"))
fig.update_traces(textposition="outside", textfont_size=9)
apply_theme(fig)
fig.update_layout(xaxis_title="", yaxis_title="% of Leads", legend_title="", height=520)
st.plotly_chart(fig, use_container_width=True)

st.info("📞 Human-only reps make **2.6× more calls per lead** and achieve higher connect rates. "
        "AI modes shift call volume to the AI channel, freeing reps for conversion — but also "
        "reducing their direct funnel throughput.")


# ═════════════════════════════════════════════════════════════════════════════
# SECTION 6 — Executive Summary & Recommendations
# ═════════════════════════════════════════════════════════════════════════════

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
st.markdown('<span class="section-num">6</span> **Executive Summary & Recommendations**',
            unsafe_allow_html=True)
st.markdown("## ")

st.markdown("""
<div class="narrative-box">

<h3>Diagnostic Framework</h3>

<p>We evaluated the AI calling pilot by comparing <b>three calling modes</b> —
human-only (control, Team B + pre-pilot months), AI-assisted (warm transfers to human reps),
and full AI bot (autonomous quoting and binding) — across <b>483 ramped rep-months</b>,
<b>4 teams</b>, and <b>4 experience cohorts</b>. Key cuts:</p>

<ul>
<li><b>Mode-level:</b> Total output (human + AI bot combined), unit economics, funnel conversion.</li>
<li><b>Team-level:</b> Pre/post pilot lift for Teams A, C, D; Team B held as clean control.</li>
<li><b>Experience-level:</b> Interaction between AI mode and rep tenure (0-6mo through 24mo+).</li>
<li><b>Economics:</b> Fully-loaded cost model ($6,500/rep/month + $0.08/min AI) vs revenue (premium × 1.5).</li>
</ul>

<h3>Key Findings</h3>

<ul>
<li><b>Human-only outperforms on every top-line metric.</b>
Close rate (26.5% vs 21.6% AI-assisted vs 17.0% full bot),
premium/rep/month ($3,748 vs $3,531 vs $3,013),
and margin/lead (-$9.52 vs -$11.70 vs -$16.17).
The AI pilot has not yet proven positive ROI at the aggregate level.</li>

<li><b>AI dramatically helps junior reps but hurts senior reps.</b>
For 0-6 month reps, full AI bot lifts premium by <b>+25.7%</b> and AI-assisted by <b>+16.1%</b>.
For 7-12 month reps, the lift is even larger: <b>+54.9%</b> (full bot) and <b>+24.9%</b> (AI-assisted).
But for 13-24 month and 24+ month reps, AI modes <b>reduce</b> premium by 1-25% —
the AI replaces human judgment that experienced reps were already executing well.</li>

<li><b>AI-assisted &gt; Full AI Bot for teams that tested both.</b>
Team C saw +19.6% premium lift with AI-assisted ($4,052) vs -10.1% with full bot ($3,045).
Team D showed a similar pattern. The warm-transfer model preserves human conversion quality
while AI handles top-of-funnel volume.</li>
</ul>

<h3>Recommendations for the Head of Sales</h3>

<ul>
<li><b>1. Do NOT scale AI calling company-wide in its current form.</b>
The aggregate numbers are clear: human-only has the best margin/lead (-$9.52 vs -$11.70 and -$16.17).
Blanket rollout would destroy value. Instead, deploy AI <b>surgically by rep experience</b>.</li>

<li><b>2. Deploy AI-assisted mode for all reps with &lt;12 months tenure.</b>
This is the highest-conviction finding: junior reps see +16% to +55% premium lift from AI support.
AI compensates for their lower connect rates and quote rates — exactly the funnel stages
where Part 1 identified the biggest leakage. Start here for immediate impact.</li>

<li><b>3. Keep experienced reps (13mo+) on human-only unless they opt in.</b>
Senior reps' close rates drop 5-8 percentage points under AI modes.
Their consultative selling skill is the company's competitive advantage on complex products.
Protect it.</li>

<li><b>4. Pause full AI bot; double down on AI-assisted warm transfers.</b>
Full bot has the worst economics across every segment except raw junior rep policy count.
The 37% AI-quote-to-bind rate is too low to justify autonomous selling.
AI-assisted preserves rep involvement while still boosting top-of-funnel by +5-8pp on connect rate.</li>

<li><b>5. Fix the real problem from Part 1: lead allocation and rep coaching.</b>
The 10.8× P90/P10 rep productivity gap is mostly driven by individual skill variance,
not team-level factors. The biggest ROI comes from coaching bottom-quartile reps
and equalizing lead quality — not from AI calling. AI is a complement, not a substitute.</li>
</ul>

</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="footer">
    ETHOS LIFE · Strategy & Operations · AI Calling Pilot Evaluation · 2024 · Confidential
</div>
""", unsafe_allow_html=True)
