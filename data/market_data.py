"""
Market data fetcher — pulls OHLCV bars and latest price from Alpaca.
"""

import pandas as pd
from alpaca_trade_api.rest import REST, TimeFrame

from config import ALPACA_API_KEY, ALPACA_SECRET_KEY, ALPACA_BASE_URL


def _get_client() -> REST:
    return REST(
        key_id=ALPACA_API_KEY,
        secret_key=ALPACA_SECRET_KEY,
        base_url=ALPACA_BASE_URL,
    )


def get_bars(ticker: str, timeframe: str = "1Hour", limit: int = 100) -> pd.DataFrame:
    """
    Fetch OHLCV bars for a ticker.
    Returns a DataFrame with columns: open, high, low, close, volume.
    """
    api = _get_client()

    tf_map = {
        "1Min": TimeFrame.Minute,
        "5Min": TimeFrame(5, "Min"),
        "15Min": TimeFrame(15, "Min"),
        "1Hour": TimeFrame.Hour,
        "1Day": TimeFrame.Day,
    }
    tf = tf_map.get(timeframe, TimeFrame.Hour)

    bars = api.get_bars(ticker, tf, limit=limit).df

    # Handle MultiIndex (symbol, timestamp)
    if isinstance(bars.index, pd.MultiIndex):
        if ticker in bars.index.get_level_values(0):
            bars = bars.loc[ticker]
        else:
            bars = bars.droplevel(0)

    bars.index = pd.to_datetime(bars.index)

    # Normalize column names to lowercase
    bars.columns = [c.lower() for c in bars.columns]

    # Select OHLCV columns — handle different naming conventions
    col_map = {}
    for target in ["open", "high", "low", "close", "volume"]:
        for col in bars.columns:
            if col.lower() == target:
                col_map[col] = target
                break

    if col_map:
        bars = bars.rename(columns=col_map)

    ohlcv_cols = [c for c in ["open", "high", "low", "close", "volume"] if c in bars.columns]
    return bars[ohlcv_cols] if ohlcv_cols else bars


def get_latest_price(ticker: str) -> dict:
    """
    Get the latest trade price and compute % change from previous close.
    Returns: {price, prev_close, pct_change, volume}
    """
    api = _get_client()

    # Latest trade
    trade = api.get_latest_trade(ticker)
    current_price = trade.price

    # Previous close from daily bars
    bars = api.get_bars(ticker, TimeFrame.Day, limit=2).df
    if isinstance(bars.index, pd.MultiIndex):
        if ticker in bars.index.get_level_values(0):
            bars = bars.loc[ticker]
        else:
            bars = bars.droplevel(0)

    # Normalize column names
    bars.columns = [c.lower() for c in bars.columns]

    if len(bars) >= 2:
        prev_close = float(bars["close"].iloc[-2])
        pct_change = ((current_price - prev_close) / prev_close) * 100
    else:
        prev_close = current_price
        pct_change = 0.0

    volume = int(bars["volume"].iloc[-1]) if len(bars) > 0 else 0

    return {
        "price": round(current_price, 2),
        "prev_close": round(prev_close, 2),
        "pct_change": round(pct_change, 2),
        "volume": volume,
    }
