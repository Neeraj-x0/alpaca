"""
LLM Decision Engine — sends structured context to Claude, returns a trading decision.
"""

import json
import logging

import anthropic

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an aggressive short-term scalping trader. You analyze 1-minute price action, technical indicators, and momentum to make rapid trading decisions within minutes.

You MUST respond with ONLY a valid JSON object in exactly this format — no markdown, no explanation, no extra text:

{
    "action": "BUY" | "SELL" | "HOLD",
    "ticker": "<TICKER>",
    "quantity": <number of shares as float>,
    "confidence": <float between 0.0 and 1.0>,
    "reasoning": "<1-2 sentence explanation of your decision>"
}

Scalping strategy guidelines:
- BUY on momentum breakouts, RSI bouncing off oversold, MACD bullish crossover, price touching lower Bollinger Band
- SELL on momentum exhaustion, RSI hitting overbought, MACD bearish crossover, price touching upper Bollinger Band, or to lock in quick profits
- HOLD only when signals are genuinely conflicting — bias toward action
- Aim for small, quick gains (0.5-2% moves) rather than holding for large swings
- React fast to price momentum — minute-level data means opportunities are fleeting
- If already holding a profitable position, consider taking profits quickly
- Set confidence based on signal alignment (0.0 = no signal, 1.0 = all signals agree)
- Quantity should be reasonable relative to available cash (BUY) or position size (SELL)
- If HOLD, set quantity to 0
"""


def get_decision(context_prompt: str) -> dict | None:
    """
    Send context to Claude and get a structured trading decision.

    Returns:
        {action, ticker, quantity, confidence, reasoning} or None on failure
    """
    if not ANTHROPIC_API_KEY:
        logger.error("ANTHROPIC_API_KEY not set — cannot call Claude.")
        return None

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=512,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Analyze the following market data and provide your trading decision:\n\n{context_prompt}",
                }
            ],
        )

        # Extract text from response
        response_text = message.content[0].text.strip()

        # Parse JSON — handle potential markdown code fences
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            response_text = "\n".join(lines[1:-1])

        decision = json.loads(response_text)

        # Validate required fields
        required = {"action", "ticker", "quantity", "confidence", "reasoning"}
        if not required.issubset(decision.keys()):
            missing = required - set(decision.keys())
            logger.error(f"Claude response missing fields: {missing}")
            return None

        # Normalize
        decision["action"] = decision["action"].upper()
        decision["quantity"] = float(decision["quantity"])
        decision["confidence"] = float(decision["confidence"])

        if decision["action"] not in ("BUY", "SELL", "HOLD"):
            logger.error(f"Invalid action from Claude: {decision['action']}")
            return None

        logger.info(
            f"Claude decision: {decision['action']} {decision['quantity']} {decision['ticker']} "
            f"(confidence: {decision['confidence']:.2f})"
        )
        return decision

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude response as JSON: {e}")
        return None
    except anthropic.APIError as e:
        logger.error(f"Anthropic API error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error calling Claude: {e}")
        return None
