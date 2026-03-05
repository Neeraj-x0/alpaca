"""
Database management — init, session, and helper queries.
"""

import logging
from datetime import datetime

from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL
from state.models import Base, Trade, PortfolioSnapshot

logger = logging.getLogger(__name__)

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(engine)
    logger.info("Database initialized.")


def log_trade(
    ticker: str,
    action: str,
    quantity: float,
    price: float,
    confidence: float,
    reasoning: str,
    risk_approved: bool,
    risk_reason: str,
    order_id: str = "",
    order_status: str = "",
):
    """Log a trade decision to the database."""
    session = SessionLocal()
    try:
        trade = Trade(
            timestamp=datetime.utcnow(),
            ticker=ticker,
            action=action,
            quantity=quantity,
            price=price,
            confidence=confidence,
            reasoning=reasoning,
            risk_approved=risk_approved,
            risk_reason=risk_reason,
            order_id=order_id,
            order_status=order_status,
        )
        session.add(trade)
        session.commit()
        logger.info(f"Logged trade: {action} {quantity} {ticker}")
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to log trade: {e}")
    finally:
        session.close()


def log_snapshot(equity: float, cash: float, daily_pnl: float, daily_pnl_pct: float, num_positions: int):
    """Log a portfolio snapshot."""
    session = SessionLocal()
    try:
        snap = PortfolioSnapshot(
            timestamp=datetime.utcnow(),
            equity=equity,
            cash=cash,
            daily_pnl=daily_pnl,
            daily_pnl_pct=daily_pnl_pct,
            num_positions=num_positions,
        )
        session.add(snap)
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to log snapshot: {e}")
    finally:
        session.close()


def get_recent_trades(ticker: str | None = None, limit: int = 5) -> list[dict]:
    """Get the most recent trades, optionally filtered by ticker."""
    session = SessionLocal()
    try:
        query = session.query(Trade).order_by(desc(Trade.timestamp))
        if ticker:
            query = query.filter(Trade.ticker == ticker)
        trades = query.limit(limit).all()
        return [t.to_dict() for t in trades]
    finally:
        session.close()


def get_all_trades(limit: int = 100) -> list[dict]:
    """Get all trades for the dashboard."""
    session = SessionLocal()
    try:
        trades = session.query(Trade).order_by(desc(Trade.timestamp)).limit(limit).all()
        return [t.to_dict() for t in trades]
    finally:
        session.close()


def get_portfolio_history(limit: int = 200) -> list[dict]:
    """Get portfolio snapshots for P&L charting."""
    session = SessionLocal()
    try:
        snaps = (
            session.query(PortfolioSnapshot)
            .order_by(PortfolioSnapshot.timestamp)
            .limit(limit)
            .all()
        )
        return [
            {
                "timestamp": s.timestamp.strftime("%Y-%m-%d %H:%M") if s.timestamp else "",
                "equity": s.equity,
                "cash": s.cash,
                "daily_pnl": s.daily_pnl,
                "daily_pnl_pct": s.daily_pnl_pct,
                "num_positions": s.num_positions,
            }
            for s in snaps
        ]
    finally:
        session.close()


def get_last_trade_time(ticker: str) -> datetime | None:
    """Get the timestamp of the last trade for a given ticker."""
    session = SessionLocal()
    try:
        trade = (
            session.query(Trade)
            .filter(Trade.ticker == ticker, Trade.risk_approved == True)
            .order_by(desc(Trade.timestamp))
            .first()
        )
        return trade.timestamp if trade else None
    finally:
        session.close()
