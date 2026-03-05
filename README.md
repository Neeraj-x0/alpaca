# 🤖 Alpaca AI Trading Bot

An AI-powered stock scalping bot that uses **Claude** to make real-time trading decisions on **Alpaca Paper Trading**. Analyzes 1-minute price action, technical indicators, and news sentiment every minute to find high-volatility opportunities.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![Claude](https://img.shields.io/badge/LLM-Claude-blueviolet?logo=anthropic)
![Alpaca](https://img.shields.io/badge/Broker-Alpaca-yellow)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red?logo=streamlit)

---

## ⚡ What It Does

Every **1 minute** during market hours:

1. **Fetches** live 1-minute OHLCV bars from Alpaca
2. **Computes** RSI(7), MACD(12,26,9), Bollinger Bands(10,2)
3. **Pulls** recent news headlines from NewsAPI
4. **Sends** everything to Claude as a structured prompt
5. **Claude returns** a JSON decision: `BUY`, `SELL`, or `HOLD` with confidence + reasoning
6. **Risk manager** validates: position limits, daily loss cap, confidence threshold, cooldown
7. **Executes** via Alpaca market order (paper trading — no real money)
8. **Logs** every decision to SQLite for the dashboard

---

## 🏗️ Architecture

```
Market Data (Alpaca) + Indicators (pandas-ta) + News (NewsAPI)
                          ↓
                   Context Builder
                          ↓
               Claude LLM Decision Engine
                          ↓
                    Risk Manager
                    ↓         ↓
              ✅ Execute    ❌ Skip + Log
                    ↓
              SQLite + Streamlit Dashboard
```

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
cd alpaca
pip install -r requirements.txt
```

### 2. Configure API Keys

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
ALPACA_API_KEY=your_key_here
ALPACA_SECRET_KEY=your_secret_here
ANTHROPIC_API_KEY=your_claude_key_here
NEWS_API_KEY=your_newsapi_key_here        # optional
```

> **Where to get keys:**
> - Alpaca: [alpaca.markets](https://alpaca.markets) (free paper trading account)
> - Claude: [console.anthropic.com](https://console.anthropic.com)
> - NewsAPI: [newsapi.org](https://newsapi.org) (free tier works)

### 3. Run the Bot

```bash
python main.py
```

### 4. Launch the Dashboard

```bash
streamlit run dashboard.py
```

Press `Ctrl+C` to stop the bot.

---

## ⚙️ Customization

All settings are in `.env` — no code changes needed:

| Setting | Default | Description |
|---|---|---|
| `WATCHLIST` | `TSLA,NVDA,AMD,MARA,COIN,SOFI,PLTR,RIVN,NIO,SOXL` | Comma-separated tickers to trade |
| `SCHEDULER_INTERVAL_MINUTES` | `1` | How often to run (minutes) |
| `MAX_POSITION_PCT` | `0.20` | Max single position (20% of portfolio) |
| `DAILY_LOSS_LIMIT_PCT` | `0.05` | Stop trading if down 5% today |
| `CONFIDENCE_THRESHOLD` | `0.5` | Min Claude confidence to execute |
| `COOLDOWN_MINUTES` | `2` | Min time between trades on same ticker |
| `CLAUDE_MODEL` | `claude-sonnet-4-20250514` | Which Claude model to use |

---

## 📁 Project Structure

```
alpaca/
├── .env                  # Your API keys (create from .env.example)
├── config.py             # Central config — reads .env
├── main.py               # Entry point — starts scheduler
├── scheduler.py          # Trading cycle orchestrator
├── dashboard.py          # Streamlit dashboard
├── data/
│   ├── market_data.py    # Alpaca OHLCV + latest price
│   ├── indicators.py     # RSI, MACD, Bollinger Bands
│   └── news.py           # NewsAPI headlines
├── engine/
│   ├── context_builder.py # Formats data → Claude prompt
│   ├── llm_engine.py     # Claude API call → JSON decision
│   └── risk_manager.py   # Safety checks before execution
├── execution/
│   └── executor.py       # Alpaca order placement
└── state/
    ├── models.py         # SQLAlchemy ORM models
    └── database.py       # DB queries & logging
```

---

## 🛡️ Risk Controls

The bot never trades without passing **all 6 checks**:

- ✅ Ticker must be in your watchlist (no hallucinated symbols)
- ✅ Claude confidence ≥ threshold
- ✅ Portfolio not down more than daily limit
- ✅ Single position never exceeds max % of portfolio
- ✅ Cooldown between trades on same ticker
- ✅ Can't sell shares you don't own

---

## ⚠️ Disclaimer

This bot uses **Alpaca Paper Trading** by default — no real money is at risk. The `ALPACA_BASE_URL` is set to `https://paper-api.alpaca.markets`. **Never** point it at the live API unless you fully understand the risks. AI trading decisions can be unpredictable. This is an educational project, not financial advice.

---

## 📜 License

MIT
