"""Bollinger Bands. Standard deviation is the population deviation (ddof=0)."""

import pandas as pd

from app.domain.strategy.indicators.registry import IndicatorSpec, ParamSpec, register, series

_BAND = (
    "Bollinger Bands wrap an SMA of close with a multiple of standard deviation. "
    "The middle band is the SMA. The upper band is the middle plus the deviation "
    "multiple. The lower band is the middle minus that multiple. A close at the "
    "lower band may bounce. A close at the upper band may fall. BB_UPPER(20, 2) "
    "and BB_LOWER(20, 2) are the usual pair. BB_MIDDLE(20) is the 20-bar SMA."
)


def _bands(
    frame: pd.DataFrame, period: int, deviation: float
) -> tuple[pd.Series, pd.Series, pd.Series]:
    middle = frame["close"].rolling(period, min_periods=period).mean()
    sigma = frame["close"].rolling(period, min_periods=period).std(ddof=0)
    return middle + deviation * sigma, middle, middle - deviation * sigma


def _upper(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_bands(frame, int(args[0]), float(args[1]))[0], frame.index)


def _middle(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_bands(frame, int(args[0]), 0)[1], frame.index)


def _lower(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_bands(frame, int(args[0]), float(args[1]))[2], frame.index)


BB_UPPER = register(
    IndicatorSpec(
        name="BB_UPPER",
        group="Bollinger Bands",
        signature="BB_UPPER(period, stddev)",
        description="Upper Bollinger Band",
        detail=_BAND,
        params=(
            ParamSpec("period", "int", 20, min=1),
            ParamSpec("stddev", "float", 2, min=0),
        ),
        compute=_upper,
    )
)

BB_MIDDLE = register(
    IndicatorSpec(
        name="BB_MIDDLE",
        group="Bollinger Bands",
        signature="BB_MIDDLE(period)",
        description="Middle Bollinger Band (SMA)",
        detail=_BAND,
        params=(ParamSpec("period", "int", 20, min=1),),
        compute=_middle,
    )
)

BB_LOWER = register(
    IndicatorSpec(
        name="BB_LOWER",
        group="Bollinger Bands",
        signature="BB_LOWER(period, stddev)",
        description="Lower Bollinger Band",
        detail=_BAND,
        params=(
            ParamSpec("period", "int", 20, min=1),
            ParamSpec("stddev", "float", 2, min=0),
        ),
        compute=_lower,
    )
)
