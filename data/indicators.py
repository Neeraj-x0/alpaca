"""
Technical indicators — RSI, MACD, Bollinger Bands via pandas-ta.
"""

import pandas as pd
import pandas_ta as ta


def compute_indicators(df: pd.DataFrame) -> dict:
    """
    Given an OHLCV DataFrame, compute indicators and return a summary dict.

    Returns:
        {
            rsi: float,
            rsi_signal: str,            # "overbought" | "oversold" | "neutral"
            macd: float,
            macd_signal: float,
            macd_histogram: float,
            macd_crossover: str,        # "bullish" | "bearish" | "neutral"
            bb_upper: float,
            bb_middle: float,
            bb_lower: float,
            bb_position: str,           # "above_upper" | "below_lower" | "within"
            latest_close: float,
        }
    """
    if df is None or len(df) < 14:
        return _empty_indicators()

    close = df["close"]

    # -- RSI (7 — faster for scalping) ---------
    rsi_series = ta.rsi(close, length=7)
    rsi = round(float(rsi_series.iloc[-1]), 2) if rsi_series is not None and len(rsi_series) > 0 else 50.0

    if rsi >= 70:
        rsi_signal = "overbought"
    elif rsi <= 30:
        rsi_signal = "oversold"
    else:
        rsi_signal = "neutral"

    # ── MACD (12, 26, 9) ───────────────────────────────
    macd_df = ta.macd(close, fast=12, slow=26, signal=9)
    if macd_df is not None and len(macd_df) > 0:
        macd_val = round(float(macd_df.iloc[-1, 0]), 4)
        macd_sig = round(float(macd_df.iloc[-1, 2]), 4)
        macd_hist = round(float(macd_df.iloc[-1, 1]), 4)

        # Crossover detection (last 2 bars)
        if len(macd_df) >= 2:
            prev_hist = float(macd_df.iloc[-2, 1])
            if prev_hist < 0 and macd_hist >= 0:
                macd_crossover = "bullish"
            elif prev_hist > 0 and macd_hist <= 0:
                macd_crossover = "bearish"
            else:
                macd_crossover = "neutral"
        else:
            macd_crossover = "neutral"
    else:
        macd_val = macd_sig = macd_hist = 0.0
        macd_crossover = "neutral"

    # -- Bollinger Bands (10, 2 -- tighter for scalping) --
    bb_df = ta.bbands(close, length=10, std=2)
    if bb_df is not None and len(bb_df) > 0:
        bb_lower = round(float(bb_df.iloc[-1, 0]), 2)
        bb_middle = round(float(bb_df.iloc[-1, 1]), 2)
        bb_upper = round(float(bb_df.iloc[-1, 2]), 2)
        latest_close = round(float(close.iloc[-1]), 2)

        if latest_close > bb_upper:
            bb_position = "above_upper"
        elif latest_close < bb_lower:
            bb_position = "below_lower"
        else:
            bb_position = "within"
    else:
        bb_upper = bb_middle = bb_lower = 0.0
        bb_position = "within"
        latest_close = round(float(close.iloc[-1]), 2) if len(close) > 0 else 0.0

    return {
        "rsi": rsi,
        "rsi_signal": rsi_signal,
        "macd": macd_val,
        "macd_signal": macd_sig,
        "macd_histogram": macd_hist,
        "macd_crossover": macd_crossover,
        "bb_upper": bb_upper,
        "bb_middle": bb_middle,
        "bb_lower": bb_lower,
        "bb_position": bb_position,
        "latest_close": latest_close,
    }


def _empty_indicators() -> dict:
    """Return default/empty indicators when data is insufficient."""
    return {
        "rsi": 50.0,
        "rsi_signal": "neutral",
        "macd": 0.0,
        "macd_signal": 0.0,
        "macd_histogram": 0.0,
        "macd_crossover": "neutral",
        "bb_upper": 0.0,
        "bb_middle": 0.0,
        "bb_lower": 0.0,
        "bb_position": "within",
        "latest_close": 0.0,
    }
