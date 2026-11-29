"""Built-in strategy presets. A new preset is a new record."""

from collections.abc import Sequence
from dataclasses import asdict, dataclass

DEFINED_CATEGORIES = (
    "Trend",
    "Mean Reversion",
    "Momentum",
    "Breakout",
    "Multi-Indicator",
)


@dataclass(frozen=True)
class Preset:
    id: str
    name: str
    description: str
    category: str
    script: str


PRESETS: tuple[Preset, ...] = (
    Preset(
        id="sma-crossover",
        name="SMA Crossover",
        description="Moving average crossover - buy when fast crosses above slow",
        category="Trend",
        script="""\
# SMA Crossover
IF SMA(20) > SMA(50) THEN BUY
IF SMA(20) < SMA(50) THEN SELL
STOPLOSS 5%
TAKEPROFIT 10%
""",
    ),
    Preset(
        id="ema-trend",
        name="EMA Trend",
        description="Exponential MA trend following with RSI confirmation",
        category="Trend",
        script="""\
# EMA Trend
IF EMA(20) > EMA(50) AND RSI(14) < 70 THEN BUY
IF EMA(20) < EMA(50) OR RSI(14) > 80 THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="triple-ema",
        name="Triple EMA",
        description="Three EMA alignment for strong trend confirmation",
        category="Trend",
        script="""\
# Triple EMA
IF EMA(8) > EMA(21) AND EMA(21) > EMA(55) THEN BUY
IF EMA(8) < EMA(21) OR EMA(21) < EMA(55) THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="rsi-contrarian",
        name="RSI Contrarian",
        description="Buy oversold, sell overbought - mean reversion strategy",
        category="Mean Reversion",
        script="""\
# RSI Contrarian
IF RSI(14) < 30 THEN BUY
IF RSI(14) > 70 THEN SELL
STOPLOSS 5%
TAKEPROFIT 10%
""",
    ),
    Preset(
        id="bollinger-bounce",
        name="Bollinger Bounce",
        description="Buy at lower band, sell at upper band",
        category="Mean Reversion",
        script="""\
# Bollinger Bounce
IF CLOSE(0) < BB_LOWER(20, 2) THEN BUY
IF CLOSE(0) > BB_UPPER(20, 2) THEN SELL
STOPLOSS 5%
TAKEPROFIT 10%
""",
    ),
    Preset(
        id="stochastic-oversold",
        name="Stochastic Oversold",
        description="Buy when stochastic is oversold with trend confirmation",
        category="Mean Reversion",
        script="""\
# Stochastic Oversold
IF STOCH_K(14, 3, 3) < 20 AND CLOSE(0) > SMA(50) THEN BUY
IF STOCH_K(14, 3, 3) > 80 THEN SELL
STOPLOSS 5%
TAKEPROFIT 10%
""",
    ),
    Preset(
        id="rsi-momentum",
        name="RSI Momentum",
        description="Ride momentum when RSI breaks above 50",
        category="Momentum",
        script="""\
# RSI Momentum
IF RSI(14) > 50 AND RSI(14) < 70 THEN BUY
IF RSI(14) < 50 OR RSI(14) > 80 THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="macd-crossover",
        name="MACD Crossover",
        description="Buy when MACD crosses above signal line",
        category="Momentum",
        script="""\
# MACD Crossover
IF MACD(12, 26, 9) > MACD_SIGNAL(12, 26, 9) THEN BUY
IF MACD(12, 26, 9) < MACD_SIGNAL(12, 26, 9) THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="macd-histogram",
        name="MACD Histogram",
        description="Trade based on MACD histogram momentum",
        category="Momentum",
        script="""\
# MACD Histogram
IF MACD_HIST(12, 26, 9) > 0 THEN BUY
IF MACD_HIST(12, 26, 9) < 0 THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="bollinger-breakout",
        name="Bollinger Breakout",
        description="Buy when price breaks above upper band",
        category="Breakout",
        script="""\
# Bollinger Breakout
IF CLOSE(0) > BB_UPPER(20, 2) THEN BUY
IF CLOSE(0) < BB_MIDDLE(20) THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="triple-confirmation",
        name="Triple Confirmation",
        description="Requires SMA, RSI, and MACD alignment",
        category="Multi-Indicator",
        script="""\
# Triple Confirmation
IF SMA(20) > SMA(50) AND RSI(14) > 50 AND MACD(12, 26, 9) > MACD_SIGNAL(12, 26, 9) THEN BUY
IF SMA(20) < SMA(50) OR RSI(14) < 40 OR MACD(12, 26, 9) < MACD_SIGNAL(12, 26, 9) THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="dual-momentum",
        name="Dual Momentum",
        description="Combines RSI momentum with moving average trend",
        category="Multi-Indicator",
        script="""\
# Dual Momentum
IF RSI(14) > 55 AND EMA(20) > EMA(50) THEN BUY
IF RSI(14) < 45 OR EMA(20) < EMA(50) THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
    Preset(
        id="conservative-blend",
        name="Conservative Blend",
        description="Low-risk strategy with multiple confirmations",
        category="Multi-Indicator",
        script="""\
# Conservative Blend
IF SMA(50) > SMA(200) AND RSI(14) > 40 AND RSI(14) < 65 AND ADX(14) > 20 THEN BUY
IF SMA(50) < SMA(200) OR RSI(14) > 75 THEN SELL
STOPLOSS 3%
TAKEPROFIT 8%
""",
    ),
    Preset(
        id="aggressive-momentum",
        name="Aggressive Momentum",
        description="High-risk high-reward momentum strategy",
        category="Multi-Indicator",
        script="""\
# Aggressive Momentum
IF RSI(14) > 60 AND MACD_HIST(12, 26, 9) > 0 AND CLOSE(0) > EMA(10) THEN BUY
IF RSI(14) < 45 OR MACD_HIST(12, 26, 9) < 0 THEN SELL
STOPLOSS 8%
TAKEPROFIT 25%
""",
    ),
    Preset(
        id="rsi-overbought-short",
        name="RSI Overbought Short",
        description="Short sell when RSI is overbought, cover when neutral",
        category="Multi-Indicator",
        script="""\
# RSI Overbought Short
IF RSI(14) > 70 THEN SHORT
IF RSI(14) < 50 THEN COVER
STOPLOSS 5%
TAKEPROFIT 10%
""",
    ),
    Preset(
        id="adaptive-trend",
        name="Adaptive Trend & Reversal",
        description="Example strategy combining Long/Short signals with multiple indicators",
        category="Multi-Indicator",
        script="""\
# Adaptive Trend & Reversal
IF EMA(20) > EMA(50) AND RSI(14) < 70 AND MACD(12, 26, 9) > MACD_SIGNAL(12, 26, 9) THEN BUY
IF EMA(20) < EMA(50) AND RSI(14) > 30 AND MACD(12, 26, 9) < MACD_SIGNAL(12, 26, 9) THEN SHORT
IF RSI(14) > 80 OR CLOSE(0) < EMA(50) THEN SELL
IF RSI(14) < 20 OR CLOSE(0) > EMA(50) THEN COVER
STOPLOSS 5%
TAKEPROFIT 15%
""",
    ),
)


def category_order(presets: Sequence[Preset]) -> list[str]:
    extras: list[str] = []
    known = set(DEFINED_CATEGORIES)
    for preset in presets:
        if preset.category not in known:
            known.add(preset.category)
            extras.append(preset.category)
    return [*DEFINED_CATEGORIES, *extras]


def presets_payload(presets: Sequence[Preset] | None = None) -> dict[str, object]:
    rows = tuple(PRESETS if presets is None else presets)
    return {
        "categories": category_order(rows),
        "presets": [asdict(preset) for preset in rows],
    }
