"""MACD line, signal, and histogram share one calculation."""

import numpy as np
import pandas as pd

from app.domain.strategy.indicators.registry import IndicatorSpec, ParamSpec, register, series
from app.domain.strategy.indicators.smoothing import ema

_PARAMS = (
    ParamSpec("fast", "int", 12, min=1),
    ParamSpec("slow", "int", 26, min=1),
    ParamSpec("signal", "int", 9, min=1),
)


def _columns(frame: pd.DataFrame, args: list[float]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    fast, slow, signal_period = (int(arg) for arg in args)
    close = frame["close"].to_numpy(dtype=float)
    macd = ema(close, fast) - ema(close, slow)
    signal = ema(macd, signal_period)
    histogram = macd - signal
    return macd, signal, histogram


def _macd(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_columns(frame, args)[0], frame.index)


def _signal(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_columns(frame, args)[1], frame.index)


def _hist(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_columns(frame, args)[2], frame.index)


_DETAIL = (
    "MACD shows the relationship between a fast and a slow exponential moving "
    "average. The MACD line is fast EMA minus slow EMA. The signal line is an "
    "EMA of the MACD line. The histogram is MACD minus signal, so it shows "
    "whether momentum is expanding or fading. The usual settings are 12, 26, 9."
)

MACD = register(
    IndicatorSpec(
        name="MACD",
        group="MACD",
        signature="MACD(fast, slow, signal)",
        description="MACD line",
        detail=_DETAIL,
        params=_PARAMS,
        compute=_macd,
    )
)

MACD_SIGNAL = register(
    IndicatorSpec(
        name="MACD_SIGNAL",
        group="MACD",
        signature="MACD_SIGNAL(fast, slow, signal)",
        description="MACD signal line",
        detail=_DETAIL,
        params=_PARAMS,
        compute=_signal,
    )
)

MACD_HIST = register(
    IndicatorSpec(
        name="MACD_HIST",
        group="MACD",
        signature="MACD_HIST(fast, slow, signal)",
        description="MACD histogram",
        detail=_DETAIL,
        params=_PARAMS,
        compute=_hist,
    )
)
