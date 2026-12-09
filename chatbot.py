"""StockHawk chatbot.

Uses Claude if the `anthropic` package is installed and an API key is found
(either the ANTHROPIC_API_KEY environment variable or a file called
api_key.txt next to this script). Otherwise it falls back to a simple
built-in helper that explains the current analysis.
"""

import os

try:
    import anthropic
except ImportError:  # package not installed
    anthropic = None

MODEL = "claude-sonnet-5-5"

SYSTEM_PROMPT = (
    "You are StockHawk, a friendly assistant inside a small stock-trend app. "
    "You explain technical indicators (moving averages, RSI, trend lines) and "
    "the analysis shown to the user. You are not a financial advisor: never "
    "promise returns, remind the user briefly that forecasts are unreliable "
    "when relevant, and keep answers short and clear."
)


def _load_key():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key.strip()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api_key.txt")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    return None


class StockHawkBot:
    def __init__(self):
        self.context = ""
        self.history = []
        key = _load_key()
        self.client = None
        if anthropic is not None and key:
            self.client = anthropic.Anthropic(api_key=key)

    @property
    def mode(self):
        return "Claude" if self.client else "Basic"

    def set_context(self, text):
        self.context = text

    def ask(self, message):
        if self.client:
            try:
                return self._ask_claude(message)
            except Exception as e:  # network, bad key, etc.
                return f"(AI error: {e})\n\n" + self._basic(message)
        return self._basic(message)

    def _ask_claude(self, message):
        self.history.append({"role": "user", "content": message})
        system = SYSTEM_PROMPT
        if self.context:
            system += "\n\nCurrent analysis shown to the user:\n" + self.context
        resp = self.client.messages.create(
            model=MODEL,
            max_tokens=600,
            system=system,
            messages=self.history[-12:],
        )
        reply = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        self.history.append({"role": "assistant", "content": reply})
        return reply

    def _basic(self, message):
        m = message.lower()
        if "rsi" in m:
            return ("RSI (Relative Strength Index) measures recent momentum from 0-100. "
                    "Above 70 is often called overbought, below 30 oversold. "
                    "It's a hint, not a guarantee.")
        if "sma" in m or "moving average" in m:
            return ("A moving average smooths price over N days. When the short one "
                    "(SMA20) is above the long one (SMA50), the trend is often considered up.")
        if any(w in m for w in ("buy", "sell", "invest", "should i")):
            return ("I can't tell you what to buy or sell, and this app's forecast is "
                    "just a trend line. Consider doing your own research or talking to a "
                    "licensed financial advisor.")
        if any(w in m for w in ("predict", "forecast", "outlook", "tomorrow", "next")):
            if self.context:
                return "Here's the current analysis:\n\n" + self.context
            return "Analyze a ticker first, then ask me about it."
        if "how" in m and "work" in m:
            return ("StockHawk fits a straight line to the last ~60 trading days, extends it "
                    "forward, and combines it with SMA20/SMA50 and RSI into a simple "
                    "Bullish/Neutral/Bearish score.")
        return ("In basic mode I can explain RSI, moving averages, and the current forecast. "
                "Add an Anthropic API key (see README) for full AI chat.")
