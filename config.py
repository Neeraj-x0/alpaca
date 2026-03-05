"""
Central configuration — loads .env and exposes all constants.
"""

import os

# ── Fix: PostgreSQL 18 sets SSL cert env vars to non-existent paths,
#    which breaks all Python HTTPS requests. Must run BEFORE any imports. ──

_cert_vars = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")
for _var in _cert_vars:
    _path = os.environ.get(_var, "")
    if _path and not os.path.exists(_path):
        os.environ.pop(_var, None)

# Point requests to the correct certifi CA bundle
try:
    import certifi
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except ImportError:
    pass

from dotenv import load_dotenv
load_dotenv()

# ── Alpaca ──────────────────────────────────────────────
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")

# ── Anthropic (Claude) ─────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── NewsAPI ─────────────────────────────────────────────
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")

# ── Watchlist (high-volatility day-trading picks) ───────
WATCHLIST = os.getenv("WATCHLIST", "TSLA,NVDA,AMD,MARA,COIN,SOFI,PLTR,RIVN,NIO,SOXL").split(",")

# ── Risk Limits ─────────────────────────────────────────
MAX_POSITION_PCT = float(os.getenv("MAX_POSITION_PCT", "0.20"))       # 20% of portfolio
DAILY_LOSS_LIMIT_PCT = float(os.getenv("DAILY_LOSS_LIMIT_PCT", "0.05"))  # 5% daily loss
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.5"))
COOLDOWN_MINUTES = int(os.getenv("COOLDOWN_MINUTES", "2"))

# ── Scheduler ───────────────────────────────────────────
SCHEDULER_INTERVAL_MINUTES = int(os.getenv("SCHEDULER_INTERVAL_MINUTES", "1"))

# ── Database ────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///trading_bot.db")

# ── Claude Model ────────────────────────────────────────
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
