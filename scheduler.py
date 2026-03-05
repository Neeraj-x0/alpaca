"""
Scheduler — orchestrates a full trading cycle and runs it on a schedule.
"""

import logging
from datetime import datetime

from data.market_data import get_bars, get_latest_price
from data.indicators import compute_indicators
from data.news import get_headlines
from engine.context_builder import build_context
from engine.llm_engine import get_decision
from engine.risk_manager import validate_decision
from execution.executor import place_order, get_portfolio
from state.database import (
    init_db,
    log_trade,
    log_snapshot,
    get_recent_trades,
    get_last_trade_time,
)
from config import WATCHLIST

logger = logging.getLogger(__name__)


def run_trading_cycle():
    """
    Run one full trading cycle for all tickers in the watchlist.

    Flow: fetch data → build context → LLM decision → risk check → execute → log
    """
    logger.info(f"{'='*60}")
    logger.info(f"Trading cycle started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"{'='*60}")

    # Get portfolio state once for all tickers
    portfolio = get_portfolio()

    # Log portfolio snapshot
    log_snapshot(
        equity=portfolio["equity"],
        cash=portfolio["cash"],
        daily_pnl=portfolio.get("daily_pnl", 0),
        daily_pnl_pct=portfolio.get("daily_pnl_pct", 0),
        num_positions=len(portfolio["positions"]),
    )

    daily_pnl_pct = portfolio.get("daily_pnl_pct", 0)

    for ticker in WATCHLIST:
        try:
            logger.info(f"\n--- Processing {ticker} ---")
            _process_ticker(ticker, portfolio, daily_pnl_pct)
        except Exception as e:
            logger.error(f"Error processing {ticker}: {e}", exc_info=True)

    logger.info(f"\nTrading cycle completed.")


def _process_ticker(ticker: str, portfolio: dict, daily_pnl_pct: float):
    """Process a single ticker through the full pipeline."""

    # ── 1. Fetch market data ───────────────────────────
    logger.info(f"[{ticker}] Fetching market data...")
    price_data = get_latest_price(ticker)
    bars = get_bars(ticker, timeframe="1Min", limit=100)
    logger.info(f"[{ticker}] Price: ${price_data['price']} ({price_data['pct_change']:+.2f}%)")

    # ── 2. Compute indicators ──────────────────────────
    logger.info(f"[{ticker}] Computing indicators...")
    indicators = compute_indicators(bars)
    logger.info(f"[{ticker}] RSI={indicators['rsi']} MACD_cross={indicators['macd_crossover']}")

    # ── 3. Fetch news ──────────────────────────────────
    logger.info(f"[{ticker}] Fetching news...")
    headlines = get_headlines(ticker, limit=5)
    logger.info(f"[{ticker}] Got {len(headlines)} headlines")

    # ── 4. Get trade history ───────────────────────────
    trade_history = get_recent_trades(ticker=ticker, limit=5)

    # ── 5. Build context prompt ────────────────────────
    context = build_context(
        ticker=ticker,
        price_data=price_data,
        indicators=indicators,
        headlines=headlines,
        portfolio=portfolio,
        trade_history=trade_history,
    )

    # ── 6. Get LLM decision ───────────────────────────
    logger.info(f"[{ticker}] Asking Claude for decision...")
    decision = get_decision(context)

    if decision is None:
        logger.warning(f"[{ticker}] No valid decision from Claude. Skipping.")
        log_trade(
            ticker=ticker, action="ERROR", quantity=0, price=price_data["price"],
            confidence=0, reasoning="LLM returned no valid decision",
            risk_approved=False, risk_reason="LLM failure",
        )
        return

    logger.info(
        f"[{ticker}] Claude says: {decision['action']} {decision['quantity']} "
        f"(confidence={decision['confidence']:.2f})"
    )

    # ── 7. Risk validation ─────────────────────────────
    last_trade_time = get_last_trade_time(ticker)
    approved, risk_reason = validate_decision(
        decision=decision,
        portfolio=portfolio,
        daily_pnl_pct=daily_pnl_pct,
        last_trade_time=last_trade_time,
    )

    logger.info(f"[{ticker}] Risk: {'APPROVED' if approved else 'REJECTED'} - {risk_reason}")

    # ── 8. Execute or skip ─────────────────────────────
    order_id = ""
    order_status = ""

    if approved and decision["action"] in ("BUY", "SELL"):
        logger.info(f"[{ticker}] Placing {decision['action']} order...")
        result = place_order(
            ticker=ticker,
            qty=decision["quantity"],
            side=decision["action"].lower(),
        )
        if result:
            order_id = result["order_id"]
            order_status = result["status"]
            logger.info(f"[{ticker}] Order placed: {order_id} ({order_status})")
        else:
            order_status = "failed"
            logger.error(f"[{ticker}] Order placement failed!")

    # ── 9. Log everything ──────────────────────────────
    log_trade(
        ticker=ticker,
        action=decision["action"],
        quantity=decision["quantity"],
        price=price_data["price"],
        confidence=decision["confidence"],
        reasoning=decision["reasoning"],
        risk_approved=approved,
        risk_reason=risk_reason,
        order_id=order_id,
        order_status=order_status,
    )
