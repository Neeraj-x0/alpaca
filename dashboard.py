"""
AI Trading Bot Dashboard
Run: streamlit run dashboard.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
from datetime import datetime

from state.database import init_db, get_all_trades, get_portfolio_history
from execution.executor import get_portfolio
from scheduler import run_trading_cycle
from config import WATCHLIST, SCHEDULER_INTERVAL_MINUTES, CONFIDENCE_THRESHOLD, COOLDOWN_MINUTES, MAX_POSITION_PCT, DAILY_LOSS_LIMIT_PCT

# ── Page Config ─────────────────────────────────────────
st.set_page_config(
    page_title="AI Trading Bot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom Theme ────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* Global */
    .stApp {
        font-family: 'Inter', sans-serif;
        background: #0a0e17;
    }

    /* Remove default streamlit padding */
    .block-container { padding-top: 1rem; }

    /* ─── Hero Header ──────────────────────────────── */
    .hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%);
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 20px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        position: relative;
        overflow: hidden;
    }
    .hero::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle at 30% 50%, rgba(99, 102, 241, 0.08) 0%, transparent 50%);
    }
    .hero-title {
        font-size: 1.75rem;
        font-weight: 800;
        letter-spacing: -0.5px;
        background: linear-gradient(135deg, #e0e7ff, #a5b4fc, #818cf8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        position: relative;
    }
    .hero-sub {
        color: rgba(255,255,255,0.45);
        font-size: 0.85rem;
        margin-top: 0.25rem;
        position: relative;
    }
    .hero-status {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(34, 197, 94, 0.1);
        border: 1px solid rgba(34, 197, 94, 0.25);
        color: #4ade80;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 4px 12px;
        border-radius: 999px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        position: relative;
    }
    .hero-status .dot {
        width: 6px; height: 6px;
        background: #4ade80;
        border-radius: 50%;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.3; }
    }

    /* ─── Metric Cards ─────────────────────────────── */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 1rem;
        margin-bottom: 1.5rem;
    }
    .kpi-card {
        background: linear-gradient(145deg, rgba(15, 23, 42, 0.8), rgba(30, 27, 75, 0.4));
        border: 1px solid rgba(99, 102, 241, 0.12);
        border-radius: 16px;
        padding: 1.25rem 1.5rem;
        transition: all 0.3s ease;
    }
    .kpi-card:hover {
        border-color: rgba(99, 102, 241, 0.3);
        transform: translateY(-2px);
        box-shadow: 0 8px 32px rgba(99, 102, 241, 0.1);
    }
    .kpi-label {
        color: rgba(255,255,255,0.4);
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        margin-bottom: 0.5rem;
    }
    .kpi-value {
        color: #f1f5f9;
        font-size: 1.6rem;
        font-weight: 700;
        letter-spacing: -0.5px;
        line-height: 1;
    }
    .kpi-delta {
        font-size: 0.8rem;
        font-weight: 600;
        margin-top: 0.4rem;
    }
    .kpi-delta.positive { color: #4ade80; }
    .kpi-delta.negative { color: #f87171; }

    /* ─── Section Headers ──────────────────────────── */
    .section {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        margin: 1.8rem 0 1rem;
        padding-bottom: 0.6rem;
        border-bottom: 1px solid rgba(255,255,255,0.06);
    }
    .section-icon {
        font-size: 1.1rem;
    }
    .section-title {
        color: #e2e8f0;
        font-size: 0.95rem;
        font-weight: 600;
        letter-spacing: -0.2px;
    }
    .section-badge {
        background: rgba(99, 102, 241, 0.12);
        color: #a5b4fc;
        font-size: 0.65rem;
        font-weight: 600;
        padding: 3px 8px;
        border-radius: 6px;
        margin-left: auto;
    }

    /* ─── Position Cards ───────────────────────────── */
    .pos-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
        gap: 0.75rem;
        margin-bottom: 1rem;
    }
    .pos-card {
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 12px;
        padding: 1rem 1.2rem;
    }
    .pos-ticker {
        font-size: 1rem;
        font-weight: 700;
        color: #f1f5f9;
    }
    .pos-detail {
        color: rgba(255,255,255,0.4);
        font-size: 0.75rem;
        margin-top: 0.25rem;
    }
    .pos-pl {
        font-size: 0.85rem;
        font-weight: 600;
        margin-top: 0.4rem;
    }
    .pos-pl.up { color: #4ade80; }
    .pos-pl.down { color: #f87171; }

    /* ─── Trade Log ────────────────────────────────── */
    .trade-row {
        display: grid;
        grid-template-columns: 140px 60px 55px 50px 60px 1fr;
        gap: 0.75rem;
        padding: 0.7rem 1rem;
        border-bottom: 1px solid rgba(255,255,255,0.04);
        align-items: center;
        font-size: 0.8rem;
    }
    .trade-row:hover {
        background: rgba(99, 102, 241, 0.04);
    }
    .trade-header {
        color: rgba(255,255,255,0.3);
        font-weight: 600;
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        border-bottom: 1px solid rgba(255,255,255,0.08);
    }
    .trade-time { color: rgba(255,255,255,0.35); font-family: monospace; font-size: 0.75rem; }
    .trade-ticker { color: #f1f5f9; font-weight: 600; }
    .trade-price { color: rgba(255,255,255,0.6); }
    .trade-reason { color: rgba(255,255,255,0.35); font-size: 0.75rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

    .action-chip {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 6px;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .chip-buy { background: rgba(34, 197, 94, 0.12); color: #4ade80; }
    .chip-sell { background: rgba(248, 113, 113, 0.12); color: #f87171; }
    .chip-hold { background: rgba(251, 191, 36, 0.1); color: #fbbf24; }
    .chip-error { background: rgba(148, 163, 184, 0.1); color: #94a3b8; }

    .conf-bar {
        height: 4px;
        border-radius: 2px;
        background: rgba(255,255,255,0.06);
        overflow: hidden;
        width: 100%;
    }
    .conf-fill {
        height: 100%;
        border-radius: 2px;
        background: linear-gradient(90deg, #818cf8, #6366f1);
    }

    /* ─── Sidebar ──────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: #0f1629;
        border-right: 1px solid rgba(255,255,255,0.06);
    }
    .sidebar-section {
        background: rgba(255,255,255,0.02);
        border: 1px solid rgba(255,255,255,0.05);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }
    .sidebar-label {
        color: rgba(255,255,255,0.35);
        font-size: 0.68rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.5rem;
    }
    .sidebar-value {
        color: #e2e8f0;
        font-size: 0.85rem;
        font-weight: 500;
    }
    .ticker-chip {
        display: inline-block;
        background: rgba(99, 102, 241, 0.1);
        border: 1px solid rgba(99, 102, 241, 0.15);
        color: #a5b4fc;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 3px 8px;
        border-radius: 6px;
        margin: 2px;
    }

    /* ─── Empty state ──────────────────────────────── */
    .empty-state {
        text-align: center;
        padding: 3rem 2rem;
        color: rgba(255,255,255,0.25);
    }
    .empty-state .icon { font-size: 2.5rem; margin-bottom: 0.75rem; }
    .empty-state .msg { font-size: 0.85rem; }

    /* ─── Hide Streamlit defaults ──────────────────── */
    #MainMenu, footer, .stDeployButton { display: none !important; }
    header[data-testid="stHeader"] { background: transparent; }
</style>
""", unsafe_allow_html=True)


# ── Initialize DB ──────────────────────────────────────
init_db()


# ── Sidebar ────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 Trading Bot")
    st.markdown("---")

    # Config display
    st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">Watchlist</div>', unsafe_allow_html=True)
    chips = "".join(f'<span class="ticker-chip">{t}</span>' for t in WATCHLIST)
    st.markdown(chips, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-label">Settings</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.4rem; font-size:0.8rem;">
        <span style="color:rgba(255,255,255,0.35)">Interval</span>
        <span style="color:#e2e8f0; text-align:right">{SCHEDULER_INTERVAL_MINUTES}m</span>
        <span style="color:rgba(255,255,255,0.35)">Confidence</span>
        <span style="color:#e2e8f0; text-align:right">{CONFIDENCE_THRESHOLD}</span>
        <span style="color:rgba(255,255,255,0.35)">Cooldown</span>
        <span style="color:#e2e8f0; text-align:right">{COOLDOWN_MINUTES}m</span>
        <span style="color:rgba(255,255,255,0.35)">Max Position</span>
        <span style="color:#e2e8f0; text-align:right">{MAX_POSITION_PCT:.0%}</span>
        <span style="color:rgba(255,255,255,0.35)">Daily Loss Cap</span>
        <span style="color:#e2e8f0; text-align:right">{DAILY_LOSS_LIMIT_PCT:.0%}</span>
    </div>
    """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("---")

    # Run button
    if st.button("⚡ Run Cycle Now", use_container_width=True, type="primary"):
        with st.spinner("Analyzing markets..."):
            run_trading_cycle()
        st.success("Done!")
        st.rerun()

    # Auto refresh
    auto_refresh = st.toggle("Auto-refresh (60s)")

    st.markdown("---")
    st.markdown(
        f'<div style="color:rgba(255,255,255,0.2); font-size:0.7rem; text-align:center;">'
        f'Last updated: {datetime.now().strftime("%H:%M:%S")}'
        f'</div>',
        unsafe_allow_html=True,
    )


# ── Fetch Data ─────────────────────────────────────────
portfolio = get_portfolio()
trades = get_all_trades(limit=100)
history = get_portfolio_history(limit=500)

equity = portfolio.get("equity", 0)
cash = portfolio.get("cash", 0)
daily_pnl = portfolio.get("daily_pnl", 0)
daily_pnl_pct = portfolio.get("daily_pnl_pct", 0)
positions = portfolio.get("positions", [])


# ── Hero Header ────────────────────────────────────────
st.markdown(f"""
<div class="hero">
    <div style="display:flex; justify-content:space-between; align-items:center;">
        <div>
            <div class="hero-title">AI Trading Dashboard</div>
            <div class="hero-sub">Claude-powered scalping on Alpaca Paper Trading</div>
        </div>
        <div class="hero-status">
            <span class="dot"></span>
            Paper Trading
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# ── KPI Cards ──────────────────────────────────────────
delta_cls = "positive" if daily_pnl >= 0 else "negative"
delta_sign = "+" if daily_pnl >= 0 else ""

st.markdown(f"""
<div class="kpi-grid">
    <div class="kpi-card">
        <div class="kpi-label">Portfolio Value</div>
        <div class="kpi-value">${equity:,.2f}</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Available Cash</div>
        <div class="kpi-value">${cash:,.2f}</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Today's P&L</div>
        <div class="kpi-value">{delta_sign}${abs(daily_pnl):,.2f}</div>
        <div class="kpi-delta {delta_cls}">{delta_sign}{daily_pnl_pct:.2%}</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Open Positions</div>
        <div class="kpi-value">{len(positions)}</div>
        <div class="kpi-delta" style="color:rgba(255,255,255,0.3)">{len(WATCHLIST)} tickers tracked</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ── Open Positions ─────────────────────────────────────
if positions:
    st.markdown(f"""
    <div class="section">
        <span class="section-icon">📈</span>
        <span class="section-title">Open Positions</span>
        <span class="section-badge">{len(positions)} active</span>
    </div>
    """, unsafe_allow_html=True)

    cards_html = '<div class="pos-grid">'
    for p in positions:
        pl = p.get("unrealized_pl", 0)
        pl_pct = p.get("unrealized_plpc", 0)
        pl_cls = "up" if pl >= 0 else "down"
        pl_sign = "+" if pl >= 0 else ""

        cards_html += f"""
        <div class="pos-card">
            <div class="pos-ticker">{p['ticker']}</div>
            <div class="pos-detail">{p['qty']:.2f} shares @ ${p.get('avg_entry', 0):.2f}</div>
            <div class="pos-detail">Value: ${p.get('market_value', 0):,.2f}</div>
            <div class="pos-pl {pl_cls}">{pl_sign}${abs(pl):,.2f} ({pl_sign}{pl_pct:.2%})</div>
        </div>"""
    cards_html += "</div>"
    st.markdown(cards_html, unsafe_allow_html=True)


# ── Equity Chart ───────────────────────────────────────
st.markdown("""
<div class="section">
    <span class="section-icon">💰</span>
    <span class="section-title">Equity Over Time</span>
</div>
""", unsafe_allow_html=True)

if history:
    hist_df = pd.DataFrame(history)
    hist_df["timestamp"] = pd.to_datetime(hist_df["timestamp"])
    st.area_chart(
        hist_df.set_index("timestamp")[["equity"]],
        use_container_width=True,
        color="#6366f1",
    )
else:
    st.markdown("""
    <div class="empty-state">
        <div class="icon">📊</div>
        <div class="msg">No equity data yet. Run a trading cycle to start tracking.</div>
    </div>
    """, unsafe_allow_html=True)


# ── Trade Log ──────────────────────────────────────────
executed_trades = [t for t in trades if t.get("risk_approved")]
rejected_trades = [t for t in trades if not t.get("risk_approved")]

tab1, tab2 = st.tabs([
    f"📋 Trade Log ({len(executed_trades)})",
    f"🛡️ Rejected ({len(rejected_trades)})",
])

with tab1:
    if executed_trades:
        # Header
        st.markdown("""
        <div class="trade-row trade-header">
            <span>Time</span><span>Ticker</span><span>Action</span>
            <span>Qty</span><span>Price</span><span>Reasoning</span>
        </div>
        """, unsafe_allow_html=True)

        for t in executed_trades[:50]:
            action = t.get("action", "HOLD")
            chip_cls = {"BUY": "chip-buy", "SELL": "chip-sell", "HOLD": "chip-hold"}.get(action, "chip-error")

            conf = t.get("confidence", 0)
            conf_pct = int(conf * 100)

            st.markdown(f"""
            <div class="trade-row">
                <span class="trade-time">{t.get('timestamp', '')}</span>
                <span class="trade-ticker">{t.get('ticker', '')}</span>
                <span><span class="action-chip {chip_cls}">{action}</span></span>
                <span class="trade-price">{t.get('quantity', 0):.1f}</span>
                <span class="trade-price">${t.get('price', 0):.2f}</span>
                <span class="trade-reason" title="{t.get('reasoning', '')}">{t.get('reasoning', '')}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="empty-state">
            <div class="icon">📝</div>
            <div class="msg">No executed trades yet. Run a cycle to generate decisions.</div>
        </div>
        """, unsafe_allow_html=True)

with tab2:
    if rejected_trades:
        for t in rejected_trades[:30]:
            st.markdown(f"""
            <div class="trade-row" style="grid-template-columns: 140px 60px 55px 1fr;">
                <span class="trade-time">{t.get('timestamp', '')}</span>
                <span class="trade-ticker">{t.get('ticker', '')}</span>
                <span><span class="action-chip chip-error">SKIP</span></span>
                <span class="trade-reason">{t.get('risk_reason', 'Unknown')}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="empty-state">
            <div class="icon">✅</div>
            <div class="msg">All decisions have passed risk checks.</div>
        </div>
        """, unsafe_allow_html=True)


# ── Auto-refresh ───────────────────────────────────────
if auto_refresh:
    import time
    time.sleep(60)
    st.rerun()
