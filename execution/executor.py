"""
Order executor — places orders and queries portfolio via Alpaca SDK.
"""

import logging
from alpaca_trade_api.rest import REST

from config import ALPACA_API_KEY, ALPACA_SECRET_KEY, ALPACA_BASE_URL

logger = logging.getLogger(__name__)


def _get_client() -> REST:
    return REST(
        key_id=ALPACA_API_KEY,
        secret_key=ALPACA_SECRET_KEY,
        base_url=ALPACA_BASE_URL,
    )


def place_order(ticker: str, qty: float, side: str) -> dict | None:
    """
    Place a market order via Alpaca.

    Args:
        ticker: Stock symbol
        qty: Number of shares (supports fractional)
        side: "buy" or "sell"

    Returns:
        {order_id, status, ticker, qty, side} or None on failure
    """
    try:
        api = _get_client()
        order = api.submit_order(
            symbol=ticker,
            qty=qty,
            side=side.lower(),
            type="market",
            time_in_force="day",
        )

        result = {
            "order_id": order.id,
            "status": order.status,
            "ticker": order.symbol,
            "qty": float(order.qty),
            "side": order.side,
        }
        logger.info(f"Order placed: {side.upper()} {qty} {ticker} — ID: {order.id}")
        return result

    except Exception as e:
        logger.error(f"Failed to place order {side} {qty} {ticker}: {e}")
        return None


def get_portfolio() -> dict:
    """
    Get current account state and positions.

    Returns:
        {equity, cash, positions: [{ticker, qty, market_value, avg_entry, unrealized_pl}]}
    """
    try:
        api = _get_client()

        # Account info
        account = api.get_account()
        equity = float(account.equity)
        cash = float(account.cash)
        last_equity = float(account.last_equity)
        daily_pnl = equity - last_equity
        daily_pnl_pct = (daily_pnl / last_equity) if last_equity > 0 else 0

        # Positions
        positions = []
        for pos in api.list_positions():
            positions.append({
                "ticker": pos.symbol,
                "qty": float(pos.qty),
                "market_value": float(pos.market_value),
                "avg_entry": float(pos.avg_entry_price),
                "unrealized_pl": float(pos.unrealized_pl),
                "unrealized_plpc": float(pos.unrealized_plpc),
            })

        return {
            "equity": equity,
            "cash": cash,
            "last_equity": last_equity,
            "daily_pnl": round(daily_pnl, 2),
            "daily_pnl_pct": round(daily_pnl_pct, 4),
            "positions": positions,
        }

    except Exception as e:
        logger.error(f"Failed to get portfolio: {e}")
        return {
            "equity": 0,
            "cash": 0,
            "last_equity": 0,
            "daily_pnl": 0,
            "daily_pnl_pct": 0,
            "positions": [],
        }


def get_position(ticker: str) -> dict | None:
    """Get a specific position."""
    try:
        api = _get_client()
        pos = api.get_position(ticker)
        return {
            "ticker": pos.symbol,
            "qty": float(pos.qty),
            "market_value": float(pos.market_value),
            "avg_entry": float(pos.avg_entry_price),
            "unrealized_pl": float(pos.unrealized_pl),
        }
    except Exception:
        return None
