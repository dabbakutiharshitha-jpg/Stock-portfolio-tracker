"""
app.py - Stock Portfolio Performance Tracker
Institutional Fintech Investment Management Platform
Features:
- Real-time market data across NSE, BSE, NYSE, NASDAQ
- Supabase Authentication & PostgreSQL persistence with local fallback
- Buy & Sell transactions with Realized & Unrealized P&L
- Multi-currency valuation with strict separation (INR and USD)
- Interactive Plotly analytics and automated CSV audit logging
"""

import os
import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import stock_data
from stock_data import (
    MARKET_NSE,
    MARKET_BSE,
    MARKET_NYSE,
    MARKET_NASDAQ,
    SUPPORTED_MARKETS,
    normalize_ticker,
    validate_ticker,
    fetch_stock_quote,
    get_usd_to_inr_rate
)
import portfolio
from portfolio import (
    calculate_holding_metrics,
    evaluate_portfolio
)
import csv_logger
from supabase_client import supabase_service


# ---------------------------------------------------------
# 1. Page Configuration & Fintech Design System
# ---------------------------------------------------------
st.set_page_config(
    page_title="Capital Pulse | Institutional Portfolio Suite",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Refined dark navy design with restrained emerald accents and full-width utilization
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    
    .stApp {
        background-color: #080c14;
        color: #f1f5f9;
    }
    
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 2.5rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 1650px;
    }
    
    /* Institutional Top Header */
    .header-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #0f172a;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 14px 22px;
        margin-bottom: 20px;
    }
    .header-logo {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 1.25rem;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.02em;
    }
    .badge-pill-cyan {
        font-size: 0.72rem;
        font-weight: 600;
        background: rgba(56, 189, 248, 0.12);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.25);
        padding: 2px 8px;
        border-radius: 6px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .badge-pill-green {
        font-size: 0.72rem;
        font-weight: 600;
        background: rgba(16, 185, 129, 0.12);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.25);
        padding: 2px 8px;
        border-radius: 6px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .header-meta {
        display: flex;
        align-items: center;
        gap: 16px;
        font-size: 0.8rem;
        color: #94a3b8;
    }
    .status-dot {
        width: 8px;
        height: 8px;
        background-color: #10b981;
        border-radius: 50%;
        display: inline-block;
        box-shadow: 0 0 8px #10b981;
    }

    /* KPI Financial Cards */
    .kpi-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 14px;
        margin-bottom: 22px;
    }
    .kpi-card {
        background: #0f172a;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
        transition: border-color 0.15s ease;
    }
    .kpi-card:hover {
        border-color: rgba(16, 185, 129, 0.35);
    }
    .kpi-eyebrow {
        font-size: 0.72rem;
        font-weight: 600;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.02em;
        line-height: 1.15;
        margin-bottom: 6px;
    }
    .kpi-subtext {
        font-size: 0.78rem;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .delta-green {
        color: #10b981;
        font-weight: 600;
    }
    .delta-red {
        color: #ef4444;
        font-weight: 600;
    }
    .delta-neutral {
        color: #94a3b8;
        font-weight: 500;
    }

    /* Panels & Cards */
    .fintech-panel {
        background: #0f172a;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 10px;
        padding: 20px 22px;
        margin-bottom: 20px;
    }
    .panel-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
        padding-bottom: 10px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    }
    .panel-title {
        font-size: 0.98rem;
        font-weight: 600;
        color: #f8fafc;
        letter-spacing: -0.01em;
    }

    /* Top / Bottom Performers */
    .performer-tile {
        background: #151e33;
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    /* Sidebar Refinement */
    div[data-testid="stSidebarNav"] {
        display: none;
    }
    section[data-testid="stSidebar"] {
        background-color: #0b111e;
        border-right: 1px solid rgba(255, 255, 255, 0.07);
    }
    
    /* Buttons */
    button[kind="primary"] {
        background-color: #10b981 !important;
        border-color: #10b981 !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        border-radius: 6px !important;
    }
    button[kind="primary"]:hover {
        background-color: #059669 !important;
    }
    button[kind="secondary"] {
        background-color: #1a2234 !important;
        border-color: rgba(255, 255, 255, 0.1) !important;
        color: #e2e8f0 !important;
        border-radius: 6px !important;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# 2. Session State & Authentication Setup
# ---------------------------------------------------------
def init_session():
    if "user" not in st.session_state:
        st.session_state.user = None
    if "quotes_cache" not in st.session_state:
        st.session_state.quotes_cache = {}
    if "last_refresh_time" not in st.session_state:
        st.session_state.last_refresh_time = None
    if "fx_rate" not in st.session_state:
        st.session_state.fx_rate = None
    if "fx_status" not in st.session_state:
        st.session_state.fx_status = "Live Sourced FX"

init_session()


def trigger_sync(force: bool = False):
    """Refreshes quotes from Yahoo Finance and synchronizes persistence."""
    if force:
        st.session_state.quotes_cache = {}

    portfolio_df = csv_logger.load_portfolio()
    fx_rate, fx_status = get_usd_to_inr_rate()
    st.session_state.fx_rate = fx_rate
    st.session_state.fx_status = fx_status

    user_id = st.session_state.user.get("id") if st.session_state.user else None

    eval_result = evaluate_portfolio(
        portfolio_df,
        quotes_cache=st.session_state.quotes_cache,
        fx_rate=st.session_state.fx_rate,
        fx_status=st.session_state.fx_status
    )
    st.session_state.last_refresh_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not portfolio_df.empty and force:
        logged, msg = csv_logger.log_performance_snapshot(eval_result["holdings_details"], user_id=user_id)
        if logged:
            st.toast(f"Snapshot recorded: {msg}", icon="💾")

    return eval_result


# ---------------------------------------------------------
# 3. Sidebar Navigation & Auth Controls
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="padding: 6px 2px 14px 2px;">
        <div style="font-size: 1.15rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">
            CAPITAL PULSE
        </div>
        <div style="font-size: 0.72rem; color: #10b981; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em;">
            Institutional Portfolio Suite
        </div>
    </div>
    """, unsafe_allow_html=True)

    # User Profile / Authentication Badge
    if st.session_state.user:
        u_email = st.session_state.user.get("email", "Authenticated User")
        st.markdown(f"""
        <div style="background: #162032; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 10px 12px; margin-bottom: 12px;">
            <div style="font-size: 0.7rem; color: #94a3b8; text-transform: uppercase; font-weight: 600;">Active Account</div>
            <div style="font-size: 0.85rem; color: #ffffff; font-weight: 600; word-break: break-all;">{u_email}</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Sign Out", use_container_width=True, type="secondary"):
            supabase_service.sign_out()
            st.session_state.user = None
            st.rerun()
    else:
        with st.expander("👤 User Authentication (Supabase)", expanded=False):
            auth_mode = st.radio("Action", ["Log In", "Register"], horizontal=True)
            auth_email = st.text_input("Email", placeholder="investor@example.com", key="auth_em")
            auth_pass = st.text_input("Password", type="password", key="auth_pw")
            
            if auth_mode == "Log In":
                if st.button("Log In", type="primary", use_container_width=True):
                    if auth_email and auth_pass:
                        ok, msg, udata = supabase_service.sign_in(auth_email, auth_pass)
                        if ok:
                            st.session_state.user = udata
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.error("Please enter email and password.")
            else:
                if st.button("Register Account", type="primary", use_container_width=True):
                    if auth_email and auth_pass:
                        ok, msg, udata = supabase_service.sign_up(auth_email, auth_pass)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.error("Please enter email and password.")

    st.divider()

    # Navigation Selection
    nav_selection = st.radio(
        "Navigation Menu",
        [
            "📊 Dashboard",
            "💼 My Portfolio",
            "➕ Add / Buy Stock",
            "📉 Sell / Trim Position",
            "🌐 Market Watch",
            "📈 Analytics & Attribution",
            "🕒 Transaction Ledger",
            "📥 Export & Audit Logs"
        ],
        index=0,
        label_visibility="collapsed"
    )

    st.divider()

    # Global Quick Refresh Button
    if st.button("🔄 Sync Live Quotes", use_container_width=True, type="primary"):
        with st.spinner("Retrieving real-time market data..."):
            trigger_sync(force=True)
            st.rerun()

    if st.session_state.last_refresh_time:
        st.caption(f"Last Synced: `{st.session_state.last_refresh_time}`")

    # Supabase Connection Status
    st.markdown("<div style='margin-top: 14px;'></div>", unsafe_allow_html=True)
    if supabase_service.is_connected():
        st.markdown("""
        <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.25); border-radius: 6px; padding: 8px 10px; font-size: 0.75rem; color: #10b981;">
            ● <b>Supabase Cloud Active</b> (RLS Enforced)
        </div>
        """, unsafe_allow_html=True)
    else:
        with st.expander("⚙️ Connect Supabase Cloud", expanded=False):
            st.caption("Enter your Supabase URL & Key to sync with cloud PostgreSQL:")
            s_url = st.text_input("Project URL", value=os.environ.get("SUPABASE_URL", ""))
            s_key = st.text_input("Anon / Service Key", value=os.environ.get("SUPABASE_KEY", ""), type="password")
            if st.button("Save & Connect"):
                if supabase_service.configure(s_url, s_key):
                    st.success("Connected to Supabase PostgreSQL!")
                    st.rerun()
                else:
                    st.error("Failed to connect with provided credentials.")


# ---------------------------------------------------------
# 4. Load Data & Compute Valuation
# ---------------------------------------------------------
portfolio_df = csv_logger.load_portfolio()
eval_result = evaluate_portfolio(
    portfolio_df,
    quotes_cache=st.session_state.quotes_cache,
    fx_rate=st.session_state.fx_rate,
    fx_status=st.session_state.fx_status
)

inr_summary = eval_result["inr_summary"]
usd_summary = eval_result["usd_summary"]
holdings_details = eval_result["holdings_details"]
combined_inr = eval_result["combined_summary_inr"]


# ---------------------------------------------------------
# 5. Top Navbar Header
# ---------------------------------------------------------
fx_label = f"1 USD = ₹{st.session_state.fx_rate:.2f}" if st.session_state.fx_rate else "FX Live"
holdings_count_total = inr_summary["holdings_count"] + usd_summary["holdings_count"]

st.markdown(f"""
<div class="header-bar">
    <div class="header-logo">
        <span>Portfolio Performance Tracker</span>
        <span class="badge-pill-green">FINTECH v3.0</span>
        <span class="badge-pill-cyan">RLS READY</span>
    </div>
    <div class="header-meta">
        <div><span class="status-dot"></span> Yahoo Finance Live</div>
        <div>💱 {fx_label}</div>
        <div>💼 {holdings_count_total} Active Positions</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# 6. Helper: Render Financial KPI Card
# ---------------------------------------------------------
def render_kpi(label: str, value_str: str, delta_val: Optional[float], delta_str: str, subtitle: str = ""):
    pill_html = ""
    if delta_val is not None:
        if delta_val > 0:
            pill_html = f'<span class="delta-green">↑ {delta_str}</span>'
        elif delta_val < 0:
            pill_html = f'<span class="delta-red">↓ {delta_str}</span>'
        else:
            pill_html = f'<span class="delta-neutral">0.00%</span>'
    elif delta_str:
        pill_html = f'<span class="delta-neutral">{delta_str}</span>'

    return f"""
    <div class="kpi-card">
        <div class="kpi-eyebrow">{label}</div>
        <div class="kpi-value">{value_str}</div>
        <div class="kpi-subtext">
            {pill_html}
            <span style="color: #64748b;">{subtitle}</span>
        </div>
    </div>
    """


# =========================================================
# SECTION 1: DASHBOARD
# =========================================================
if nav_selection == "📊 Dashboard":
    if portfolio_df.empty:
        st.markdown("""
        <div class="fintech-panel" style="text-align: center; padding: 48px 24px;">
            <div style="font-size: 2.5rem; margin-bottom: 12px;">📊</div>
            <div style="font-size: 1.25rem; font-weight: 700; color: #ffffff; margin-bottom: 6px;">Your Investment Portfolio is Empty</div>
            <div style="color: #94a3b8; font-size: 0.9rem; max-width: 500px; margin: 0 auto 20px auto;">
                Add your first stock holding from Indian (NSE / BSE) or US (NYSE / NASDAQ) exchanges to activate real-time valuation, realized & unrealized P&L, and automated logging.
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Segment Tabs: Indian Equities, US Equities, Consolidated Global View
        view_tabs = st.tabs(["🇮🇳 Indian Equities (INR)", "🇺🇸 US Equities (USD)", "🌐 Consolidated View (Sourced FX)"])

        # ----- TAB 1: INR DASHBOARD -----
        with view_tabs[0]:
            if inr_summary["holdings_count"] == 0:
                st.info("No Indian stock holdings in your portfolio. Use **➕ Add / Buy Stock** to add NSE or BSE equities.")
            else:
                if not inr_summary.get("is_complete", True):
                    st.warning(f"Incomplete Valuation: Live prices unavailable for {', '.join(inr_summary.get('missing_tickers', []))}. Totals reflect verified holdings only.")

                # Top 5 KPI Cards Grid
                k_val = f"₹{inr_summary['current_market_value']:,.2f}"
                k_inv = f"₹{inr_summary['total_investment']:,.2f}"
                u_pnl = inr_summary['unrealized_profit_loss']
                u_ret = inr_summary['percentage_return']
                u_sign = "+" if u_pnl >= 0 else ""
                r_pnl = inr_summary.get('realized_profit_loss', 0.0)
                r_sign = "+" if r_pnl >= 0 else ""

                kpi_cards_html = f"""
                <div class="kpi-container">
                    {render_kpi("Portfolio Value", k_val, None, f"{inr_summary['holdings_count']} Positions", "Active")}
                    {render_kpi("Invested Capital", k_inv, None, "Acquisition Cost", "Basis")}
                    {render_kpi("Unrealized P&L", f"{u_sign}₹{u_pnl:,.2f}", u_pnl, f"{u_sign}{u_ret:.2f}%", "Open Positions")}
                    {render_kpi("Realized P&L", f"{r_sign}₹{r_pnl:,.2f}", r_pnl, "Completed Sales", "Cash Booked")}
                """

                # Safe evaluation of day_change_reliable
                if inr_summary.get("day_change_reliable", False) and inr_summary.get("day_gain_loss") is not None:
                    d_gl = inr_summary["day_gain_loss"]
                    d_pct = inr_summary.get("day_gain_loss_pct", 0.0) or 0.0
                    d_sign = "+" if d_gl >= 0 else ""
                    kpi_cards_html += render_kpi("Today's Gain / Loss", f"{d_sign}₹{d_gl:,.2f}", d_gl, f"{d_sign}{d_pct:.2f}%", "Intraday")
                else:
                    kpi_cards_html += render_kpi("Today's Gain / Loss", "Market Closed", None, "Session Ended", "Awaiting Quotes")

                kpi_cards_html += "</div>"
                st.markdown(kpi_cards_html, unsafe_allow_html=True)

                # Charts Row: Large Performance Bar & Asset Allocation Donut
                c_left, c_right = st.columns([1.2, 0.8])
                inr_valid = [h for h in holdings_details if h["currency"] == "INR" and h["has_valid_price"]]

                with c_left:
                    st.markdown("""
                    <div class="fintech-panel">
                        <div class="panel-header">
                            <span class="panel-title">Capital Invested vs. Current Valuation</span>
                            <span style="font-size: 0.75rem; color: #94a3b8;">Asset-wise comparison (INR)</span>
                        </div>
                    """, unsafe_allow_html=True)
                    if inr_valid:
                        df_inr_v = pd.DataFrame(inr_valid)
                        fig_b = go.Figure(data=[
                            go.Bar(name='Capital Invested', x=df_inr_v['ticker'], y=df_inr_v['total_investment'], marker_color='#334155'),
                            go.Bar(name='Current Value', x=df_inr_v['ticker'], y=df_inr_v['current_market_value'], marker_color='#10b981')
                        ])
                        fig_b.update_layout(
                            barmode='group',
                            template="plotly_dark",
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            margin=dict(t=10, b=10, l=10, r=10),
                            height=300,
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                        )
                        st.plotly_chart(fig_b, use_container_width=True)
                    st.markdown("</div>", unsafe_allow_html=True)

                with c_right:
                    st.markdown("""
                    <div class="fintech-panel">
                        <div class="panel-header">
                            <span class="panel-title">Asset Allocation</span>
                            <span style="font-size: 0.75rem; color: #94a3b8;">Distribution by Value</span>
                        </div>
                    """, unsafe_allow_html=True)
                    if inr_valid:
                        df_inr_v = pd.DataFrame(inr_valid)
                        fig_d = px.pie(
                            df_inr_v,
                            values="current_market_value",
                            names="ticker",
                            hole=0.55,
                            color_discrete_sequence=['#10b981', '#06b6d4', '#3b82f6', '#6366f1', '#8b5cf6', '#ec4899']
                        )
                        fig_d.update_layout(
                            template="plotly_dark",
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            margin=dict(t=10, b=10, l=10, r=10),
                            height=300
                        )
                        st.plotly_chart(fig_d, use_container_width=True)
                    st.markdown("</div>", unsafe_allow_html=True)

                # Best & Lowest Performer Highlights
                col_best, col_worst = st.columns(2)
                best_h = inr_summary.get("best_performer")
                worst_h = inr_summary.get("worst_performer")

                with col_best:
                    if best_h:
                        b_r = best_h.get("percentage_return", 0.0)
                        b_p = best_h.get("profit_loss", 0.0)
                        st.markdown(f"""
                        <div class="performer-tile" style="border-left: 4px solid #10b981;">
                            <div>
                                <div style="font-size: 0.7rem; color: #10b981; font-weight: 700; text-transform: uppercase;">Top Performing Holding</div>
                                <div style="font-weight: 700; font-size: 1rem; color: #ffffff;">{best_h['ticker']} <span style="font-size: 0.8rem; color: #94a3b8; font-weight: normal;">({best_h['company_name']})</span></div>
                            </div>
                            <div style="text-align: right;">
                                <div style="font-size: 1.15rem; font-weight: 700; color: #10b981;">+{b_r:.2f}%</div>
                                <div style="font-size: 0.78rem; color: #94a3b8;">+₹{b_p:,.2f}</div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                with col_worst:
                    if worst_h:
                        w_r = worst_h.get("percentage_return", 0.0)
                        w_p = worst_h.get("profit_loss", 0.0)
                        w_col = "#ef4444" if w_r < 0 else "#10b981"
                        st.markdown(f"""
                        <div class="performer-tile" style="border-left: 4px solid {w_col};">
                            <div>
                                <div style="font-size: 0.7rem; color: {w_col}; font-weight: 700; text-transform: uppercase;">Lowest Performing Holding</div>
                                <div style="font-weight: 700; font-size: 1rem; color: #ffffff;">{worst_h['ticker']} <span style="font-size: 0.8rem; color: #94a3b8; font-weight: normal;">({worst_h['company_name']})</span></div>
                            </div>
                            <div style="text-align: right;">
                                <div style="font-size: 1.15rem; font-weight: 700; color: {w_col};">{w_r:+.2f}%</div>
                                <div style="font-size: 0.78rem; color: #94a3b8;">₹{w_p:+,.2f}</div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

        # ----- TAB 2: USD DASHBOARD -----
        with view_tabs[1]:
            if usd_summary["holdings_count"] == 0:
                st.info("No US stock holdings in your portfolio. Use **➕ Add / Buy Stock** to add NYSE or NASDAQ equities.")
            else:
                if not usd_summary.get("is_complete", True):
                    st.warning(f"Incomplete Valuation: Live prices unavailable for {', '.join(usd_summary.get('missing_tickers', []))}.")

                uk_val = f"${usd_summary['current_market_value']:,.2f}"
                uk_inv = f"${usd_summary['total_investment']:,.2f}"
                uu_pnl = usd_summary['unrealized_profit_loss']
                uu_ret = usd_summary['percentage_return']
                uu_sign = "+" if uu_pnl >= 0 else ""
                ur_pnl = usd_summary.get('realized_profit_loss', 0.0)
                ur_sign = "+" if ur_pnl >= 0 else ""

                ukpi_html = f"""
                <div class="kpi-container">
                    {render_kpi("Portfolio Value", uk_val, None, f"{usd_summary['holdings_count']} Positions", "Active")}
                    {render_kpi("Invested Capital", uk_inv, None, "Acquisition Cost", "Basis")}
                    {render_kpi("Unrealized P&L", f"{uu_sign}${uu_pnl:,.2f}", uu_pnl, f"{uu_sign}{uu_ret:.2f}%", "Open Positions")}
                    {render_kpi("Realized P&L", f"{ur_sign}${ur_pnl:,.2f}", ur_pnl, "Completed Sales", "Cash Booked")}
                """

                if usd_summary.get("day_change_reliable", False) and usd_summary.get("day_gain_loss") is not None:
                    ud_gl = usd_summary["day_gain_loss"]
                    ud_pct = usd_summary.get("day_gain_loss_pct", 0.0) or 0.0
                    ud_sign = "+" if ud_gl >= 0 else ""
                    ukpi_html += render_kpi("Today's Gain / Loss", f"{ud_sign}${ud_gl:,.2f}", ud_gl, f"{ud_sign}{ud_pct:.2f}%", "Intraday")
                else:
                    ukpi_html += render_kpi("Today's Gain / Loss", "Market Closed", None, "Session Ended", "Awaiting Quotes")

                ukpi_html += "</div>"
                st.markdown(ukpi_html, unsafe_allow_html=True)

                # Charts Row
                uc_left, uc_right = st.columns([1.2, 0.8])
                usd_valid = [h for h in holdings_details if h["currency"] == "USD" and h["has_valid_price"]]

                with uc_left:
                    st.markdown("""
                    <div class="fintech-panel">
                        <div class="panel-header">
                            <span class="panel-title">Capital Invested vs. Current Valuation</span>
                            <span style="font-size: 0.75rem; color: #94a3b8;">Asset-wise comparison (USD)</span>
                        </div>
                    """, unsafe_allow_html=True)
                    if usd_valid:
                        df_usd_v = pd.DataFrame(usd_valid)
                        fig_ub = go.Figure(data=[
                            go.Bar(name='Capital Invested', x=df_usd_v['ticker'], y=df_usd_v['total_investment'], marker_color='#334155'),
                            go.Bar(name='Current Value', x=df_usd_v['ticker'], y=df_usd_v['current_market_value'], marker_color='#38bdf8')
                        ])
                        fig_ub.update_layout(
                            barmode='group',
                            template="plotly_dark",
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            margin=dict(t=10, b=10, l=10, r=10),
                            height=300,
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                        )
                        st.plotly_chart(fig_ub, use_container_width=True)
                    st.markdown("</div>", unsafe_allow_html=True)

                with uc_right:
                    st.markdown("""
                    <div class="fintech-panel">
                        <div class="panel-header">
                            <span class="panel-title">Asset Allocation</span>
                            <span style="font-size: 0.75rem; color: #94a3b8;">Distribution by Value</span>
                        </div>
                    """, unsafe_allow_html=True)
                    if usd_valid:
                        df_usd_v = pd.DataFrame(usd_valid)
                        fig_ud = px.pie(
                            df_usd_v,
                            values="current_market_value",
                            names="ticker",
                            hole=0.55,
                            color_discrete_sequence=['#38bdf8', '#818cf8', '#a855f7', '#ec4899', '#f43f5e']
                        )
                        fig_ud.update_layout(
                            template="plotly_dark",
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            margin=dict(t=10, b=10, l=10, r=10),
                            height=300
                        )
                        st.plotly_chart(fig_ud, use_container_width=True)
                    st.markdown("</div>", unsafe_allow_html=True)

        # ----- TAB 3: CONSOLIDATED GLOBAL VIEW -----
        with view_tabs[2]:
            st.markdown("""
            <div style="margin-bottom: 16px;">
                <div style="font-size: 1.05rem; font-weight: 600; color: #ffffff;">Consolidated Portfolio Valuation</div>
                <div style="font-size: 0.8rem; color: #94a3b8;">Integrates Indian and US equities using live exchange rates. INR and USD are never blended without conversion.</div>
            </div>
            """, unsafe_allow_html=True)

            if combined_inr:
                cu_val = f"₹{combined_inr['current_market_value']:,.2f}"
                cu_inv = f"₹{combined_inr['total_investment']:,.2f}"
                cu_pnl = combined_inr['unrealized_profit_loss']
                cu_ret = combined_inr['percentage_return']
                cu_sign = "+" if cu_pnl >= 0 else ""
                cur_pnl = combined_inr.get('realized_profit_loss', 0.0)
                cur_sign = "+" if cur_pnl >= 0 else ""

                st.markdown(f"""
                <div class="kpi-container">
                    {render_kpi("Global Market Value", cu_val, None, "Consolidated (INR)", "All Assets")}
                    {render_kpi("Global Invested", cu_inv, None, "Total Basis", "Combined")}
                    {render_kpi("Global Unrealized P&L", f"{cu_sign}₹{cu_pnl:,.2f}", cu_pnl, f"{cu_sign}{cu_ret:.2f}%", "Open Positions")}
                    {render_kpi("Global Realized P&L", f"{cur_sign}₹{cur_pnl:,.2f}", cur_pnl, "Completed Sales", "Cash Booked")}
                    {render_kpi("FX Conversion Rate", f"₹{combined_inr['fx_rate']:.2f}", None, "USD / INR", "Yahoo Finance Live")}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.warning("Live USD to INR rate unavailable to compute consolidated total.")

        # Bottom Section: Historical Valuation Timeline & Recent Transactions Feed
        st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)
        col_t_left, col_t_right = st.columns([1.3, 0.7])
        hist_df = csv_logger.load_performance_history()
        trans_df = csv_logger.load_transactions()

        with col_t_left:
            st.markdown("""
            <div class="fintech-panel">
                <div class="panel-header">
                    <span class="panel-title">Portfolio Valuation History (Timeline)</span>
                    <span style="font-size: 0.75rem; color: #94a3b8;">Snapshots Logged</span>
                </div>
            """, unsafe_allow_html=True)
            if not hist_df.empty:
                h_copy = hist_df.copy()
                h_copy["Timestamp"] = pd.to_datetime(h_copy["Timestamp"])
                h_agg = h_copy.groupby(["Timestamp", "Currency"])["Current_Market_Value"].sum().reset_index()

                fig_line = px.line(
                    h_agg,
                    x="Timestamp",
                    y="Current_Market_Value",
                    color="Currency",
                    markers=True,
                    color_discrete_map={"INR": "#10b981", "USD": "#38bdf8"}
                )
                fig_line.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(t=10, b=10, l=10, r=10),
                    height=260,
                    xaxis_title=None,
                    yaxis_title="Valuation"
                )
                st.plotly_chart(fig_line, use_container_width=True)
            else:
                st.caption("No valuation history recorded yet. Sync quotes to record snapshots.")
            st.markdown("</div>", unsafe_allow_html=True)

        with col_t_right:
            st.markdown("""
            <div class="fintech-panel">
                <div class="panel-header">
                    <span class="panel-title">Recent Transactions Ledger</span>
                    <span style="font-size: 0.75rem; color: #94a3b8;">Latest Buy & Sell Orders</span>
                </div>
            """, unsafe_allow_html=True)
            if not trans_df.empty:
                recent_t = trans_df.iloc[::-1].head(5)
                for _, tr in recent_t.iterrows():
                    t_type = tr["Type"]
                    t_badge = "badge-pill-green" if t_type == "BUY" else "badge-pill-cyan"
                    c_sym = "₹" if tr["Currency"] == "INR" else "$"
                    pnl_html = ""
                    if t_type == "SELL":
                        rpnl = float(tr.get("Realized_PnL", 0.0))
                        col = "#10b981" if rpnl >= 0 else "#ef4444"
                        pnl_html = f"<div style='font-size:0.75rem; color:{col}; font-weight:600;'>Realized: {c_sym}{rpnl:+,.2f}</div>"

                    st.markdown(f"""
                    <div style="border-bottom: 1px solid rgba(255,255,255,0.05); padding: 8px 0; display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <span class="{t_badge}">{t_type}</span>
                            <span style="font-weight: 600; font-size: 0.88rem; color: #ffffff; margin-left: 6px;">{tr['Ticker']}</span>
                            <div style="font-size: 0.72rem; color: #64748b;">{tr['Timestamp']}</div>
                        </div>
                        <div style="text-align: right;">
                            <div style="font-size: 0.82rem; color: #ffffff; font-weight: 600;">{tr['Quantity']} @ {c_sym}{float(tr['Price']):,.2f}</div>
                            {pnl_html}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.caption("No buy or sell transactions recorded yet.")
            st.markdown("</div>", unsafe_allow_html=True)


# =========================================================
# SECTION 2: MY PORTFOLIO
# =========================================================
elif nav_selection == "💼 My Portfolio":
    st.markdown("""
    <div style="margin-bottom: 18px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Active Portfolio Holdings</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Detailed institutional breakdown of current stock positions across all exchanges.</div>
    </div>
    """, unsafe_allow_html=True)

    if portfolio_df.empty:
        st.info("No active holdings found in your portfolio.")
    else:
        mkt_filter = st.selectbox("Filter by Exchange", ["All Markets"] + SUPPORTED_MARKETS)
        filtered = holdings_details
        if mkt_filter != "All Markets":
            filtered = [h for h in filtered if h["market"] == mkt_filter]

        rows = []
        for h in filtered:
            c_sym = "₹" if h["currency"] == "INR" else "$"
            cp_str = f"{c_sym}{h['current_price']:,.2f}" if h["current_price"] else "Unavailable"
            mv_str = f"{c_sym}{h['current_market_value']:,.2f}" if h["current_market_value"] else "N/A"
            pnl = h["profit_loss"]
            pnl_str = f"{'+' if (pnl or 0) >= 0 else ''}{c_sym}{(pnl or 0):,.2f}" if pnl is not None else "N/A"
            ret = h["percentage_return"]
            ret_str = f"{'+' if (ret or 0) >= 0 else ''}{(ret or 0):.2f}%" if ret is not None else "N/A"

            rows.append({
                "Ticker": h["ticker"],
                "Company Name": h["company_name"],
                "Exchange": h["market"],
                "Currency": h["currency"],
                "Shares Owned": f"{h['quantity']:,.4f}",
                "Avg Buy Price": f"{c_sym}{h['purchase_price']:,.2f}",
                "Current Price": cp_str,
                "Invested Basis": f"{c_sym}{h['total_investment']:,.2f}",
                "Market Value": mv_str,
                "Unrealized P&L": pnl_str,
                "Return %": ret_str,
                "Quote Status": h["data_status"]
            })

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# =========================================================
# SECTION 3: ADD / BUY STOCK
# =========================================================
elif nav_selection == "➕ Add / Buy Stock":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Execute Buy Order</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Validate stock quotes in real-time and register acquisition with automatic transaction logging.</div>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_r = st.columns([1.1, 0.9], gap="large")

    with col_l:
        st.markdown("""
        <div class="fintech-panel">
            <div class="panel-header">
                <span class="panel-title">Order Entry</span>
                <span style="font-size: 0.75rem; color: #10b981;">Live Pre-validation</span>
            </div>
        """, unsafe_allow_html=True)

        buy_mkt = st.selectbox("Exchange", SUPPORTED_MARKETS, index=0)
        c_code = "INR" if buy_mkt in [MARKET_NSE, MARKET_BSE] else "USD"
        c_sym = "₹" if c_code == "INR" else "$"

        hint = "e.g., RELIANCE, TCS, INFY" if buy_mkt in [MARKET_NSE, MARKET_BSE] else "e.g., AAPL, NVDA, MSFT"
        raw_sym = st.text_input(f"Stock Symbol ({hint})", placeholder=hint).strip().upper()

        preview_q = None
        if raw_sym:
            norm_s = normalize_ticker(raw_sym, buy_mkt)
            with st.spinner("Checking market data..."):
                ok, _, qdata, err = validate_ticker(raw_sym, buy_mkt)
                if ok:
                    preview_q = qdata
                    st.success(f"Verified: **{qdata.get('company_name')}** (`{norm_s}`) — Quote: **{c_sym}{qdata.get('current_price'):,.2f}**")
                else:
                    st.error(f"Market Notice: {err}")

        def_p = float(preview_q["current_price"]) if preview_q and preview_q.get("current_price") else 100.0
        buy_price = st.number_input(f"Execution Price ({c_sym})", min_value=0.01, value=def_p, step=1.0, format="%.2f")
        buy_qty = st.number_input("Share Quantity", min_value=0.0001, value=10.0, step=1.0, format="%.4f")

        total_outlay = buy_price * buy_qty
        st.markdown(f"""
        <div style="background: #151e33; border: 1px solid rgba(255,255,255,0.06); border-radius: 6px; padding: 10px 14px; margin: 14px 0;">
            <div style="font-size: 0.7rem; color: #94a3b8; text-transform: uppercase;">Total Capital Required</div>
            <div style="font-size: 1.3rem; font-weight: 700; color: #10b981;">{c_sym}{total_outlay:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Confirm Buy Order", type="primary", use_container_width=True):
            if not raw_sym:
                st.error("Please enter a stock symbol.")
            elif buy_price <= 0 or buy_qty <= 0:
                st.error("Price and quantity must be greater than zero.")
            else:
                norm_s = normalize_ticker(raw_sym, buy_mkt)
                u_id = st.session_state.user.get("id") if st.session_state.user else None
                success, msg = csv_logger.add_or_update_holding(
                    ticker=norm_s,
                    market=buy_mkt,
                    currency=c_code,
                    purchase_price=buy_price,
                    quantity=buy_qty,
                    user_id=u_id
                )
                if success:
                    st.success(f"🎉 {msg}")
                    trigger_sync(force=True)
                    st.rerun()
                else:
                    st.error(msg)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_r:
        st.markdown("""
        <div class="fintech-panel">
            <div class="panel-header">
                <span class="panel-title">Institutional Guidelines</span>
            </div>
            <div style="font-size: 0.85rem; color: #cbd5e1; line-height: 1.6;">
                <p><b>🇮🇳 Indian Equities (NSE / BSE)</b><br>
                Currency: <code>INR (₹)</code><br>
                Suffixes (<code>.NS</code> / <code>.BO</code>) are appended automatically.</p>

                <p style="margin-top: 12px;"><b>🇺🇸 US Equities (NYSE / NASDAQ)</b><br>
                Currency: <code>USD ($)</code><br>
                Supports whole and fractional shares.</p>

                <p style="margin-top: 12px;"><b>Transactions & Realized P&L</b><br>
                Every Buy order logs to <code>data/transactions.csv</code> and syncs to Supabase PostgreSQL when connected.</p>
            </div>
        </div>
        """, unsafe_allow_html=True)


# =========================================================
# SECTION 4: SELL / TRIM POSITION
# =========================================================
elif nav_selection == "📉 Sell / Trim Position":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Execute Sell / Liquidation Order</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Sell whole or partial holdings to book realized profit or loss and record transactions.</div>
    </div>
    """, unsafe_allow_html=True)

    if portfolio_df.empty:
        st.info("No active positions available to sell.")
    else:
        active_tickers = [h["ticker"] for h in holdings_details]
        sel_sell_ticker = st.selectbox("Select Position to Sell", active_tickers)

        if sel_sell_ticker:
            target_h = next(h for h in holdings_details if h["ticker"] == sel_sell_ticker)
            c_sym = "₹" if target_h["currency"] == "INR" else "$"
            max_qty = float(target_h["quantity"])
            cur_price = float(target_h["current_price"]) if target_h["current_price"] else float(target_h["purchase_price"])

            st.markdown(f"""
            <div class="fintech-panel">
                <div class="panel-header">
                    <span class="panel-title">Position Summary: {sel_sell_ticker}</span>
                    <span style="font-size: 0.75rem; color: #94a3b8;">Acquisition: {c_sym}{target_h['purchase_price']:,.2f} / share</span>
                </div>
                <div style="display: flex; gap: 24px; font-size: 0.85rem; margin-bottom: 12px;">
                    <div>Shares Owned: <b>{max_qty:,.4f}</b></div>
                    <div>Latest Quote: <b>{c_sym}{cur_price:,.2f}</b></div>
                    <div>Total Invested: <b>{c_sym}{target_h['total_investment']:,.2f}</b></div>
                </div>
            """, unsafe_allow_html=True)

            scol1, scol2 = st.columns(2)
            with scol1:
                sell_p = st.number_input(f"Execution Sell Price ({c_sym})", min_value=0.01, value=cur_price, step=1.0, format="%.2f")
            with scol2:
                sell_q = st.number_input("Shares to Sell", min_value=0.0001, max_value=max_qty, value=max_qty, step=1.0, format="%.4f")

            # Realized P&L Preview
            est_pnl = round((sell_p - float(target_h["purchase_price"])) * sell_q, 2)
            est_col = "#10b981" if est_pnl >= 0 else "#ef4444"

            st.markdown(f"""
            <div style="background: #151e33; border: 1px solid rgba(255,255,255,0.06); border-radius: 6px; padding: 10px 14px; margin: 12px 0;">
                <div style="font-size: 0.7rem; color: #94a3b8; text-transform: uppercase;">Estimated Realized P&L to Book</div>
                <div style="font-size: 1.3rem; font-weight: 700; color: {est_col};">{c_sym}{est_pnl:+,.2f}</div>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Execute Sell Order", type="primary", use_container_width=True):
                u_id = st.session_state.user.get("id") if st.session_state.user else None
                ok, msg, pnl_booked = csv_logger.sell_holding(sel_sell_ticker, sell_p, sell_q, user_id=u_id)
                if ok:
                    st.success(f"Order executed: {msg}")
                    trigger_sync(force=True)
                    st.rerun()
                else:
                    st.error(msg)
            st.markdown("</div>", unsafe_allow_html=True)


# =========================================================
# SECTION 5: MARKET WATCH
# =========================================================
elif nav_selection == "🌐 Market Watch":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Market Watch & Real-Time Quotes</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Detailed price quotes, day ranges, and 52-week statistics directly from Yahoo Finance.</div>
    </div>
    """, unsafe_allow_html=True)

    if not holdings_details:
        st.info("No stocks currently in portfolio to display in watchlist.")
    else:
        mw_data = []
        for h in holdings_details:
            t = h["ticker"]
            q = st.session_state.quotes_cache.get(t) or fetch_stock_quote(t, h["market"])
            c_sym = "₹" if h["currency"] == "INR" else "$"
            dc = q.get("day_change")
            dp = q.get("day_change_pct")
            chg_str = f"{'+' if (dc or 0) >= 0 else ''}{c_sym}{(dc or 0):,.2f} ({'+' if (dp or 0) >= 0 else ''}{(dp or 0):.2f}%)" if dc is not None else "—"

            mw_data.append({
                "Ticker": t,
                "Company": q.get("company_name", t),
                "Exchange": h["market"],
                "Last Price": f"{c_sym}{q.get('current_price', 0):,.2f}" if q.get("current_price") else "Unavailable",
                "Session Change": chg_str,
                "Day High": f"{c_sym}{q.get('day_high', 0):,.2f}" if q.get("day_high") else "—",
                "Day Low": f"{c_sym}{q.get('day_low', 0):,.2f}" if q.get("day_low") else "—",
                "52W High": f"{c_sym}{q.get('fifty_two_week_high', 0):,.2f}" if q.get("fifty_two_week_high") else "—",
                "52W Low": f"{c_sym}{q.get('fifty_two_week_low', 0):,.2f}" if q.get("fifty_two_week_low") else "—",
                "Status": q.get("data_status", "Unavailable")
            })
        st.dataframe(pd.DataFrame(mw_data), use_container_width=True, hide_index=True)

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div class="fintech-panel">
        <div class="panel-header">
            <span class="panel-title">🔍 Global Stock Telemetry Inspector</span>
        </div>
    """, unsafe_allow_html=True)

    qcol1, qcol2, qcol3 = st.columns([1, 2, 1])
    with qcol1:
        qm = st.selectbox("Exchange", SUPPORTED_MARKETS, key="mw_qm")
    with qcol2:
        qs = st.text_input("Symbol", placeholder="e.g. MSFT, INFY, TATAMOTORS").strip().upper()
    with qcol3:
        st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)
        btn_q = st.button("Inspect Quote", type="primary", use_container_width=True)

    if btn_q and qs:
        with st.spinner("Fetching quote..."):
            ns = normalize_ticker(qs, qm)
            qres = fetch_stock_quote(ns, qm)
            if qres.get("current_price"):
                c_sym = "₹" if qres["currency"] == "INR" else "$"
                st.success(f"**{qres['company_name']}** (`{ns}`) — Status: **{qres['data_status']}**")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Price", f"{c_sym}{qres['current_price']:,.2f}")
                dc = qres.get("day_change") or 0.0
                dp = qres.get("day_change_pct") or 0.0
                m2.metric("Intraday Change", f"{c_sym}{dc:,.2f}", f"{dp:+.2f}%")
                m3.metric("Day High / Low", f"{c_sym}{qres.get('day_high') or '-'}", f"Low: {c_sym}{qres.get('day_low') or '-'}")
                m4.metric("52W Range", f"{c_sym}{qres.get('fifty_two_week_high') or '-'}", f"Low: {c_sym}{qres.get('fifty_two_week_low') or '-'}")
            else:
                st.error("Quote unavailable for this symbol.")
    st.markdown("</div>", unsafe_allow_html=True)


# =========================================================
# SECTION 6: ANALYTICS & ATTRIBUTION
# =========================================================
elif nav_selection == "📈 Analytics & Attribution":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Financial Analytics & Performance Attribution</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Waterfall return distributions, asset concentration, and multi-currency exposure.</div>
    </div>
    """, unsafe_allow_html=True)

    if portfolio_df.empty:
        st.info("No active holdings found for analytics.")
    else:
        atab1, atab2, atab3 = st.tabs(["🇮🇳 Indian Analytics", "🇺🇸 US Analytics", "💱 Currency Breakdown"])

        with atab1:
            inr_v = [h for h in holdings_details if h["currency"] == "INR" and h["has_valid_price"]]
            if inr_v:
                df_iv = pd.DataFrame(inr_v)
                st.markdown("##### Stock Return % (Waterfall)")
                colors = ['#10b981' if r >= 0 else '#ef4444' for r in df_iv['percentage_return']]
                fig_w = go.Figure(go.Bar(
                    x=df_iv['percentage_return'],
                    y=df_iv['ticker'],
                    orientation='h',
                    marker_color=colors,
                    text=[f"{r:+.2f}%" for r in df_iv['percentage_return']],
                    textposition='auto'
                ))
                fig_w.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
                st.plotly_chart(fig_w, use_container_width=True)

        with atab2:
            usd_v = [h for h in holdings_details if h["currency"] == "USD" and h["has_valid_price"]]
            if usd_v:
                df_uv = pd.DataFrame(usd_v)
                st.markdown("##### Stock Return % (Waterfall)")
                colors_u = ['#10b981' if r >= 0 else '#ef4444' for r in df_uv['percentage_return']]
                fig_uw = go.Figure(go.Bar(
                    x=df_uv['percentage_return'],
                    y=df_uv['ticker'],
                    orientation='h',
                    marker_color=colors_u,
                    text=[f"{r:+.2f}%" for r in df_uv['percentage_return']],
                    textposition='auto'
                ))
                fig_uw.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=280)
                st.plotly_chart(fig_uw, use_container_width=True)

        with atab3:
            if combined_inr and st.session_state.fx_rate:
                inr_w = inr_summary["current_market_value"]
                usd_w_inr = usd_summary["current_market_value"] * st.session_state.fx_rate
                c_df = pd.DataFrame([
                    {"Market Segment": "Indian Equities (INR)", "Valuation_INR": inr_w},
                    {"Market Segment": "US Equities (Converted INR)", "Valuation_INR": usd_w_inr}
                ])
                fig_cp = px.pie(c_df, values="Valuation_INR", names="Market Segment", hole=0.55, color_discrete_sequence=['#10b981', '#38bdf8'])
                fig_cp.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=320)
                st.plotly_chart(fig_cp, use_container_width=True)


# =========================================================
# SECTION 7: TRANSACTION LEDGER
# =========================================================
elif nav_selection == "🕒 Transaction Ledger":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Order History & Transactions Ledger</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Complete audit trail of all Buy and Sell executions with booked Realized P&L.</div>
    </div>
    """, unsafe_allow_html=True)

    trans_df = csv_logger.load_transactions()
    if trans_df.empty:
        st.info("No transaction orders recorded yet.")
    else:
        st.markdown(f"**Total Executions:** `{len(trans_df)}`")
        st.dataframe(trans_df.iloc[::-1], use_container_width=True, hide_index=True)


# =========================================================
# SECTION 8: EXPORT & AUDIT LOGS
# =========================================================
elif nav_selection == "📥 Export & Audit Logs":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <div style="font-size: 1.35rem; font-weight: 700; color: #ffffff; letter-spacing: -0.02em;">Data Export & CSV Audit Center</div>
        <div style="font-size: 0.82rem; color: #94a3b8;">Export holdings, buy/sell transactions, and valuation history snapshots.</div>
    </div>
    """, unsafe_allow_html=True)

    d1, d2, d3 = st.columns(3)
    p_bytes = portfolio_df.to_csv(index=False).encode('utf-8')
    t_bytes = csv_logger.load_transactions().to_csv(index=False).encode('utf-8')
    h_bytes = csv_logger.load_performance_history().to_csv(index=False).encode('utf-8')

    with d1:
        st.markdown("""
        <div class="fintech-panel">
            <div class="panel-header"><span class="panel-title">Active Holdings</span></div>
            <div style="font-size: 0.8rem; color: #94a3b8; margin-bottom: 12px;">portfolio.csv</div>
        """, unsafe_allow_html=True)
        st.download_button("Download Holdings CSV", data=p_bytes, file_name="portfolio.csv", mime="text/csv", type="primary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with d2:
        st.markdown("""
        <div class="fintech-panel">
            <div class="panel-header"><span class="panel-title">Transaction Ledger</span></div>
            <div style="font-size: 0.8rem; color: #94a3b8; margin-bottom: 12px;">transactions.csv (Buy/Sell)</div>
        """, unsafe_allow_html=True)
        st.download_button("Download Transactions CSV", data=t_bytes, file_name="transactions.csv", mime="text/csv", type="secondary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with d3:
        st.markdown("""
        <div class="fintech-panel">
            <div class="panel-header"><span class="panel-title">Valuation History</span></div>
            <div style="font-size: 0.8rem; color: #94a3b8; margin-bottom: 12px;">performance_history.csv</div>
        """, unsafe_allow_html=True)
        st.download_button("Download History CSV", data=h_bytes, file_name="performance_history.csv", mime="text/csv", type="secondary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
