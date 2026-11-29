"""Docs and the node catalog served to the editor and a future canvas."""

import app.domain.strategy.indicators  # noqa: F401
from app.domain.strategy.indicators.registry import REGISTRY, IndicatorSpec, ParamSpec
from app.domain.strategy.ir import Action

GROUP_ORDER = (
    "Price",
    "Moving Averages",
    "Oscillators",
    "MACD",
    "Bollinger Bands",
    "Other",
)

FUNCTION_ORDER = (
    "OPEN",
    "HIGH",
    "LOW",
    "CLOSE",
    "VOLUME",
    "SMA",
    "EMA",
    "RSI",
    "STOCH_K",
    "STOCH_D",
    "CCI",
    "MFI",
    "MACD",
    "MACD_SIGNAL",
    "MACD_HIST",
    "BB_UPPER",
    "BB_MIDDLE",
    "BB_LOWER",
    "ATR",
    "ADX",
    "OBV",
)

SYNTAX = """\
# Comments start with #

# Long positions (buy low, sell high)
IF <condition> THEN BUY|SELL

# Short positions (sell high, buy back low)
IF <condition> THEN SHORT|COVER

# Nested syntax with blocks
if (<condition>) {
    BUY|SELL|SHORT|COVER
} else {
    BUY|SELL|SHORT|COVER
}

STOPLOSS <percent>%
TAKEPROFIT <percent>%

Comparisons: >  <  >=  <=  =
Combine them with AND and OR. Parentheses group a condition.
Names are not case sensitive.
"""

ACTIONS: tuple[tuple[Action, str, str], ...] = (
    (
        Action.BUY,
        "Open a long position",
        "Buy to open. You are long the market and profit if price rises. "
        "BUY only opens when the account is flat.",
    ),
    (
        Action.SELL,
        "Close a long position",
        "Sell to close a long. SELL does nothing when the account is flat or short.",
    ),
    (
        Action.SHORT,
        "Open a short position",
        "Sell to open. You are short the market and profit if price falls. "
        "SHORT only opens when the account is flat.",
    ),
    (
        Action.COVER,
        "Close a short position",
        "Buy to close a short. COVER does nothing when the account is flat or long.",
    ),
)

CONCEPTS: tuple[tuple[str, str], ...] = (
    (
        "Price data (OHLCV)",
        "Each bar has five values. OPEN is the first price. HIGH is the highest price. "
        "LOW is the lowest price. CLOSE is the last price. VOLUME is how much traded. "
        "Pass a number of bars ago: CLOSE(0) is the current close and "
        "CLOSE(1) is the previous close.",
    ),
    (
        "Long versus short",
        "Long (BUY) means you buy hoping price goes up, then SELL to get out. "
        "Short (SHORT) means you sell hoping price goes down, then COVER to buy it back. "
        "The account holds one position. An action that does not match "
        "the current side is ignored, "
        "so a flip is two rules in order: exit, then enter.",
    ),
    (
        "Stop loss and take profit",
        "STOPLOSS 5% closes the trade if it loses 5% from the entry price. "
        "TAKEPROFIT 15% closes the trade if it gains 15% from the entry price. "
        "On a short, the stop sits above the entry and the target sits below it. "
        "If both are touched on the same bar, the stop fills. "
        "Each script can set one stop and one target.",
    ),
    (
        "Total Return",
        "Profit or loss as a percentage of starting capital. +20% means the account made 20%.",
    ),
    (
        "Sharpe Ratio",
        "Risk-adjusted return: average bar return divided by how much those returns vary, "
        "annualized with a 365-day year. The risk-free rate is 0. Above 1 is good. "
        "Above 2 is great. Negative means the average bar lost money.",
    ),
    (
        "Max Drawdown",
        "The largest peak-to-trough drop of the equity curve. -20% means the account was "
        "once down 20% from its highest equity.",
    ),
    (
        "Win Rate",
        "Percentage of closed trades that made money. A trade that finishes exactly flat "
        "counts as a trade and as neither a win nor a loss.",
    ),
    (
        "Profit Factor",
        "Gross winning profit divided by gross losing loss. Above 1 means wins outweighed losses. "
        "Empty when there are no losing trades.",
    ),
    (
        "CAGR",
        "Compound annual growth rate: the average yearly return that would turn starting "
        "capital into ending equity over the first-to-last bar span.",
    ),
    (
        "Volatility",
        "How much bar returns swing, annualized. Higher means a rougher equity curve.",
    ),
    (
        "Exposure",
        "Percentage of bars where the account had a position open, including bars that "
        "entered and exited.",
    ),
    (
        "Trades, Win, Loss, Avg Win",
        "Trades is the number of closed trades. Win and Loss split that count by positive "
        "and negative profit. Avg Win is the average profit of the winning trades, as a "
        "percent of the capital deployed on each of those trades.",
    ),
)


def _param(param: ParamSpec) -> dict[str, object]:
    return {
        "name": param.name,
        "type": param.type,
        "default": param.default,
        "min": param.min,
        "max": param.max,
    }


def _function(spec: IndicatorSpec) -> dict[str, object]:
    return {
        "name": spec.name,
        "group": spec.group,
        "signature": spec.signature,
        "description": spec.description,
        "detail": spec.detail,
        "params": [_param(param) for param in spec.params],
    }


def catalog_payload() -> dict[str, object]:
    ordered = [REGISTRY[name] for name in FUNCTION_ORDER]
    return {
        "syntax": SYNTAX,
        "groups": list(GROUP_ORDER),
        "functions": [_function(spec) for spec in ordered],
        "actions": [
            {"name": action.value, "description": description, "detail": detail}
            for action, description, detail in ACTIONS
        ],
        "concepts": [{"title": title, "body": body} for title, body in CONCEPTS],
    }
