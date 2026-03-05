"""
Context builder — formats raw data into a structured prompt for Claude.
"""

from datetime import datetime


def build_context(
    ticker: str,
    price_data: dict,
    indicators: dict,
    headlines: list[str],
    portfolio: dict,
    trade_history: list[dict],
) -> str:
    """
    Build a structured context prompt for the LLM decision engine.

    Args:
        ticker: Stock ticker symbol
        price_data: {price, prev_close, pct_change, volume}
        indicators: {rsi, rsi_signal, macd, macd_signal, macd_crossover, bb_position, ...}
        headlines: List of recent news headline strings
        portfolio: {equity, cash, positions: [{ticker, qty, market_value, avg_entry}]}
        trade_history: List of recent trade dicts [{ticker, action, qty, price, timestamp, reasoning}]
    """

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ── Price & Market Data ─────────────────────────────
    price_section = f"""## Current Market Data for {ticker}
- **Price**: ${price_data.get('price', 'N/A')}
- **Previous Close**: ${price_data.get('prev_close', 'N/A')}
- **Change**: {price_data.get('pct_change', 0):.2f}%
- **Volume**: {price_data.get('volume', 0):,}
- **Timestamp**: {now}"""

    # ── Technical Indicators ────────────────────────────
    indicators_section = f"""## Technical Indicators
- **RSI (14)**: {indicators.get('rsi', 'N/A')} → Signal: {indicators.get('rsi_signal', 'neutral')}
- **MACD**: {indicators.get('macd', 'N/A')} | Signal: {indicators.get('macd_signal', 'N/A')} | Histogram: {indicators.get('macd_histogram', 'N/A')}
- **MACD Crossover**: {indicators.get('macd_crossover', 'neutral')}
- **Bollinger Bands**: Upper={indicators.get('bb_upper', 'N/A')} | Middle={indicators.get('bb_middle', 'N/A')} | Lower={indicators.get('bb_lower', 'N/A')}
- **BB Position**: Price is {indicators.get('bb_position', 'within')} the bands"""

    # ── News Headlines ──────────────────────────────────
    if headlines:
        news_items = "\n".join(f"  - {h}" for h in headlines[:5])
        news_section = f"""## Recent News Headlines
{news_items}"""
    else:
        news_section = "## Recent News Headlines\n  - No recent news available"

    # ── Portfolio State ─────────────────────────────────
    equity = portfolio.get("equity", 0)
    cash = portfolio.get("cash", 0)
    positions = portfolio.get("positions", [])

    if positions:
        pos_lines = "\n".join(
            f"  - {p['ticker']}: {p['qty']} shares @ avg ${p.get('avg_entry', 'N/A')} "
            f"(market value: ${p.get('market_value', 'N/A')})"
            for p in positions
        )
    else:
        pos_lines = "  - No open positions"

    portfolio_section = f"""## Current Portfolio
- **Total Equity**: ${equity:,.2f}
- **Available Cash**: ${cash:,.2f}
- **Open Positions**:
{pos_lines}"""

    # ── Trade History ───────────────────────────────────
    if trade_history:
        history_lines = "\n".join(
            f"  - [{t.get('timestamp', 'N/A')}] {t.get('action', '?')} "
            f"{t.get('qty', 0)} {t.get('ticker', '?')} @ ${t.get('price', 'N/A')} "
            f"— {t.get('reasoning', 'no reason logged')}"
            for t in trade_history[:5]
        )
    else:
        history_lines = "  - No recent trades"

    history_section = f"""## Recent Trade History (last 5)
{history_lines}"""

    # ── Full Prompt ─────────────────────────────────────
    full_context = f"""{price_section}

{indicators_section}

{news_section}

{portfolio_section}

{history_section}"""

    return full_context
