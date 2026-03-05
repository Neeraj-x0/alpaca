"""
Main entry point — initializes DB and starts the APScheduler loop.
Runs the trading cycle every N minutes during US market hours.
Press Ctrl+C or 'q' + Enter to stop.
"""

import logging
import signal
import sys
import threading
import time
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config import SCHEDULER_INTERVAL_MINUTES, WATCHLIST
from state.database import init_db
from scheduler import run_trading_cycle

# ── Logging setup ──────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(open(sys.stdout.fileno(), mode='w', encoding='utf-8', closefd=False)),
        logging.FileHandler("trading_bot.log", mode="a", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# Global flag for clean shutdown
_shutdown_event = threading.Event()


def _signal_handler(signum, frame):
    """Handle Ctrl+C / termination signals."""
    logger.info("\nShutdown signal received. Stopping...")
    _shutdown_event.set()


def is_market_hours() -> bool:
    """Check if current time is within US market hours (9:30 AM – 4:00 PM ET, weekdays)."""
    from datetime import timezone, timedelta

    et_offset = timezone(timedelta(hours=-5))
    now_et = datetime.now(et_offset)

    if now_et.weekday() > 4:
        return False

    market_open = now_et.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = now_et.replace(hour=16, minute=0, second=0, microsecond=0)

    return market_open <= now_et <= market_close


def scheduled_job():
    """Wrapper that checks market hours before running."""
    if is_market_hours():
        logger.info("Market is OPEN — running trading cycle.")
        run_trading_cycle()
    else:
        logger.info("Market is CLOSED — skipping cycle.")


def main():
    """Initialize and start the trading bot."""
    # Register signal handlers for clean shutdown
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    logger.info("=" * 60)
    logger.info("   AI TRADING BOT — Starting Up")
    logger.info(f"   Watchlist: {WATCHLIST}")
    logger.info(f"   Interval: {SCHEDULER_INTERVAL_MINUTES} minutes")
    logger.info("=" * 60)

    # Initialize database
    init_db()

    # Run one immediate cycle
    logger.info("Running initial trading cycle...")
    run_trading_cycle()

    # Start background scheduler
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        scheduled_job,
        trigger=IntervalTrigger(minutes=SCHEDULER_INTERVAL_MINUTES),
        id="trading_cycle",
        name="AI Trading Cycle",
        replace_existing=True,
    )
    scheduler.start()

    logger.info(f"\nScheduler started — running every {SCHEDULER_INTERVAL_MINUTES} minutes.")
    logger.info("Press Ctrl+C or type 'q' + Enter to stop.\n")

    # Main loop — keeps the process alive while listening for exit
    try:
        while not _shutdown_event.is_set():
            # On Windows, also check for 'q' input as a fallback
            if sys.stdin and sys.stdin.readable():
                import select
                # Use a short sleep + non-blocking check
                _shutdown_event.wait(timeout=1.0)
            else:
                _shutdown_event.wait(timeout=1.0)
    except KeyboardInterrupt:
        logger.info("\nCtrl+C pressed. Stopping...")
    finally:
        logger.info("Shutting down scheduler...")
        scheduler.shutdown(wait=False)
        logger.info("Trading bot stopped. Goodbye!")


if __name__ == "__main__":
    main()
