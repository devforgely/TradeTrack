"""Moving averages on close."""

import pandas as pd

from app.domain.strategy.indicators.registry import IndicatorSpec, ParamSpec, register, series
from app.domain.strategy.indicators.smoothing import ema


def _sma(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    period = int(args[0])
    return series(frame["close"].rolling(period, min_periods=period).mean(), frame.index)


def _ema(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(ema(frame["close"].to_numpy(dtype=float), int(args[0])), frame.index)


SMA = register(
    IndicatorSpec(
        name="SMA",
        group="Moving Averages",
        signature="SMA(period)",
        description="Simple Moving Average",
        detail=(
            "The average close over the last N bars. SMA(50) is the average of the last "
            "50 closes. If price is above SMA(50), the market has been rising relative "
            "to that window."
        ),
        params=(ParamSpec("period", "int", 20, min=1),),
        compute=_sma,
    )
)

EMA = register(
    IndicatorSpec(
        name="EMA",
        group="Moving Averages",
        signature="EMA(period)",
        description="Exponential Moving Average",
        detail=(
            "An average that gives more weight to recent closes, so it reacts faster "
            "than an SMA of the same length. The first value is seeded with an SMA."
        ),
        params=(ParamSpec("period", "int", 20, min=1),),
        compute=_ema,
    )
)
