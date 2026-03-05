"""
News headline fetcher — pulls recent headlines from NewsAPI.
"""

import logging
from newsapi import NewsApiClient

from config import NEWS_API_KEY

logger = logging.getLogger(__name__)


def get_headlines(ticker: str, limit: int = 5) -> list[str]:
    """
    Fetch recent news headlines related to a ticker.
    Returns a list of headline strings. Falls back to empty list on error.
    """
    if not NEWS_API_KEY:
        logger.warning("NEWS_API_KEY not set — skipping news fetch.")
        return []

    try:
        client = NewsApiClient(api_key=NEWS_API_KEY)

        # Map common tickers to company names for better search results
        ticker_names = {
            "AAPL": "Apple",
            "MSFT": "Microsoft",
            "GOOGL": "Google Alphabet",
            "AMZN": "Amazon",
            "TSLA": "Tesla",
            "META": "Meta Facebook",
            "NVDA": "NVIDIA",
            "NFLX": "Netflix",
            "JPM": "JPMorgan",
            "V": "Visa",
            "AMD": "AMD",
            "MARA": "Marathon Digital",
            "COIN": "Coinbase",
            "SOFI": "SoFi Technologies",
            "PLTR": "Palantir",
            "RIVN": "Rivian",
            "NIO": "NIO Electric Vehicle",
            "SOXL": "Semiconductor ETF",
        }
        query = ticker_names.get(ticker, ticker)

        response = client.get_everything(
            q=query,
            language="en",
            sort_by="publishedAt",
            page_size=limit,
        )

        articles = response.get("articles", [])
        headlines = [
            article["title"]
            for article in articles
            if article.get("title") and article["title"] != "[Removed]"
        ]

        return headlines[:limit]

    except Exception as e:
        logger.error(f"Failed to fetch news for {ticker}: {e}")
        return []
