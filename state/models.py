"""
SQLAlchemy models — Trade log and PortfolioSnapshot.
"""

from datetime import datetime

from sqlalchemy import Column, Integer, Float, String, DateTime, Boolean, Text
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Trade(Base):
    """Record of every trading decision (executed or rejected)."""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    ticker = Column(String(10), nullable=False, index=True)
    action = Column(String(4), nullable=False)          # BUY, SELL, HOLD
    quantity = Column(Float, default=0)
    price = Column(Float, default=0)
    confidence = Column(Float, default=0)
    reasoning = Column(Text, default="")
    risk_approved = Column(Boolean, default=False)
    risk_reason = Column(String(500), default="")
    order_id = Column(String(100), default="")
    order_status = Column(String(50), default="")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S") if self.timestamp else "",
            "ticker": self.ticker,
            "action": self.action,
            "quantity": self.quantity,
            "price": self.price,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "risk_approved": self.risk_approved,
            "risk_reason": self.risk_reason,
            "order_id": self.order_id,
            "order_status": self.order_status,
        }


class PortfolioSnapshot(Base):
    """Periodic snapshot of portfolio state for tracking P&L over time."""
    __tablename__ = "portfolio_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    equity = Column(Float, default=0)
    cash = Column(Float, default=0)
    daily_pnl = Column(Float, default=0)
    daily_pnl_pct = Column(Float, default=0)
    num_positions = Column(Integer, default=0)
