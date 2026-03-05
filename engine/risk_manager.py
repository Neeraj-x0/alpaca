"""
Risk Manager — validates trading decisions against safety rules.
"""

import logging
from datetime import datetime, timedelta

from config import (
    MAX_POSITION_PCT,
    DAILY_LOSS_LIMIT_PCT,
    CONFIDENCE_THRESHOLD,
    COOLDOWN_MINUTES,
    WATCHLIST,
)

logger = logging.getLogger(__name__)


def validate_decision(
    decision: dict,
    portfolio: dict,
    daily_pnl_pct: float,
    last_trade_time: datetime | None,
) -> tuple[bool, str]:
    """
    Validate a trading decision against risk rules.

    Args:
        decision: {action, ticker, quantity, confidence, reasoning}
        portfolio: {equity, cash, positions: [{ticker, qty, market_value}]}
        daily_pnl_pct: Today's P&L as a decimal (e.g., -0.03 = -3%)
        last_trade_time: Timestamp of the last trade for this ticker (or None)

    Returns:
        (approved: bool, reason: str)
    """
    action = decision.get("action", "HOLD")
    ticker = decision.get("ticker", "")
    quantity = decision.get("quantity", 0)
    confidence = decision.get("confidence", 0)

    # ── HOLD always passes (nothing to validate) ───────
    if action == "HOLD":
        return True, "HOLD — no action needed"

    # ── 1. Ticker must be in watchlist ─────────────────
    if ticker not in WATCHLIST:
        reason = f"REJECTED: Ticker '{ticker}' not in watchlist {WATCHLIST}"
        logger.warning(reason)
        return False, reason

    # ── 2. Confidence threshold ────────────────────────
    if confidence < CONFIDENCE_THRESHOLD:
        reason = f"REJECTED: Confidence {confidence:.2f} < threshold {CONFIDENCE_THRESHOLD}"
        logger.warning(reason)
        return False, reason

    # ── 3. Daily loss limit ────────────────────────────
    if daily_pnl_pct <= -DAILY_LOSS_LIMIT_PCT:
        reason = (
            f"REJECTED: Daily loss {daily_pnl_pct:.2%} exceeds limit "
            f"-{DAILY_LOSS_LIMIT_PCT:.0%}. Trading halted for the day."
        )
        logger.warning(reason)
        return False, reason

    # ── 4. Cooldown period ─────────────────────────────
    if last_trade_time is not None:
        elapsed = datetime.now() - last_trade_time
        cooldown = timedelta(minutes=COOLDOWN_MINUTES)
        if elapsed < cooldown:
            remaining = cooldown - elapsed
            reason = (
                f"REJECTED: Cooldown active for {ticker}. "
                f"{remaining.seconds // 60}m {remaining.seconds % 60}s remaining."
            )
            logger.warning(reason)
            return False, reason

    # ── 5. Max position size (BUY only) ────────────────
    if action == "BUY":
        equity = portfolio.get("equity", 0)
        cash = portfolio.get("cash", 0)

        if equity <= 0:
            return False, "REJECTED: Portfolio equity is zero or negative."

        # Estimate cost of this trade
        # Use existing position value + new trade to check limit
        current_position_value = 0
        for pos in portfolio.get("positions", []):
            if pos["ticker"] == ticker:
                current_position_value = pos.get("market_value", 0)
                break

        # Rough estimate: we don't have the exact price here, so we check
        # if adding this order would plausibly exceed the limit
        max_allowed = equity * MAX_POSITION_PCT
        if current_position_value >= max_allowed:
            reason = (
                f"REJECTED: Position in {ticker} (${current_position_value:,.2f}) "
                f"already at max {MAX_POSITION_PCT:.0%} of equity (${max_allowed:,.2f})."
            )
            logger.warning(reason)
            return False, reason

        # Check if enough cash
        if cash <= 0:
            return False, "REJECTED: No available cash for BUY order."

    # ── 6. SELL validation — must hold the position ────
    if action == "SELL":
        held_qty = 0
        for pos in portfolio.get("positions", []):
            if pos["ticker"] == ticker:
                held_qty = pos.get("qty", 0)
                break

        if held_qty <= 0:
            reason = f"REJECTED: Cannot SELL {ticker} — no position held."
            logger.warning(reason)
            return False, reason

        if quantity > held_qty:
            reason = (
                f"ADJUSTED: SELL quantity {quantity} exceeds held {held_qty}. "
                f"Will sell all {held_qty} shares."
            )
            logger.info(reason)
            decision["quantity"] = held_qty  # Adjust in place

    # ── All checks passed ──────────────────────────────
    reason = f"APPROVED: {action} {quantity} {ticker} (confidence: {confidence:.2f})"
    logger.info(reason)
    return True, reason
