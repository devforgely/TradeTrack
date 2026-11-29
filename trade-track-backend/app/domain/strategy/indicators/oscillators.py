"""Oscillators."""

import numpy as np
import pandas as pd

from app.domain.strategy.indicators.registry import IndicatorSpec, ParamSpec, register, series
from app.domain.strategy.indicators.smoothing import wilder


def _rsi(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    period = int(args[0])
    close = frame["close"].to_numpy(dtype=float)
    delta = np.diff(close, prepend=np.nan)
    gain = np.where(np.isnan(delta), np.nan, np.maximum(delta, 0))
    loss = np.where(np.isnan(delta), np.nan, np.maximum(-delta, 0))
    avg_gain = wilder(gain, period)
    avg_loss = wilder(loss, period)
    rsi = np.full(len(close), np.nan)
    for index in range(len(close)):
        if np.isnan(avg_gain[index]) or np.isnan(avg_loss[index]):
            continue
        if avg_loss[index] == 0:
            rsi[index] = 100.0
        else:
            rs = avg_gain[index] / avg_loss[index]
            rsi[index] = 100 - (100 / (1 + rs))
    return series(rsi, frame.index)


def _stochastic(frame: pd.DataFrame, args: list[float]) -> tuple[pd.Series, pd.Series]:
    k_period, smooth, d_period = (int(arg) for arg in args)
    low_n = frame["low"].rolling(k_period, min_periods=k_period).min()
    high_n = frame["high"].rolling(k_period, min_periods=k_period).max()
    span = high_n - low_n
    raw = (frame["close"] - low_n) / span * 100
    raw = raw.where(span != 0)
    k_line = raw.rolling(smooth, min_periods=smooth).mean()
    d_line = k_line.rolling(d_period, min_periods=d_period).mean()
    return k_line, d_line


def _stoch_k(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_stochastic(frame, args)[0], frame.index)


def _stoch_d(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(_stochastic(frame, args)[1], frame.index)


def _cci(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    period = int(args[0])
    typical = (frame["high"] + frame["low"] + frame["close"]) / 3
    mean = typical.rolling(period, min_periods=period).mean()
    deviation = typical.rolling(period, min_periods=period).apply(
        lambda window: np.mean(np.abs(window - window.mean())),
        raw=True,
    )
    cci = (typical - mean) / (0.015 * deviation)
    return series(cci.where(deviation != 0), frame.index)


def _mfi(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    period = int(args[0])
    typical = (frame["high"] + frame["low"] + frame["close"]) / 3
    flow = typical * frame["volume"]
    change = typical.diff()
    positive = flow.where(change > 0, 0.0)
    negative = flow.where(change < 0, 0.0)
    positive_sum = positive.rolling(period, min_periods=period).sum()
    negative_sum = negative.rolling(period, min_periods=period).sum()
    ratio = positive_sum / negative_sum
    mfi = 100 - (100 / (1 + ratio))
    mfi = mfi.where(negative_sum != 0, 100.0)
    mfi = mfi.where(positive_sum.notna())
    return series(mfi, frame.index)


_STOCH_PARAMS = (
    ParamSpec("k", "int", 14, min=1),
    ParamSpec("smooth", "int", 3, min=1),
    ParamSpec("d", "int", 3, min=1),
)

RSI = register(
    IndicatorSpec(
        name="RSI",
        group="Oscillators",
        signature="RSI(period)",
        description="Relative Strength Index (0-100)",
        detail=(
            "Measures how fast price is rising versus falling, on a 0-100 scale. "
            "RSI above 70 is often called overbought and may be due for a pullback. "
            "RSI below 30 is often called oversold and may be due for a bounce. "
            "Around 50 is neutral. RSI(14) < 30 means the last 14 bars have been "
            "weak enough to count as oversold."
        ),
        params=(ParamSpec("period", "int", 14, min=1),),
        compute=_rsi,
    )
)

STOCH_K = register(
    IndicatorSpec(
        name="STOCH_K",
        group="Oscillators",
        signature="STOCH_K(k, slow, d)",
        description="Stochastic %K",
        detail=(
            "Compares the close to the high-low range over the last k bars, then "
            "smooths it. STOCH_K(14, 3, 3) is the slowed %K line. Readings under 20 "
            "are oversold. Readings over 80 are overbought."
        ),
        params=_STOCH_PARAMS,
        compute=_stoch_k,
    )
)

STOCH_D = register(
    IndicatorSpec(
        name="STOCH_D",
        group="Oscillators",
        signature="STOCH_D(k, slow, d)",
        description="Stochastic %D",
        detail=(
            "The smoothed signal line of stochastic %K. STOCH_D(14, 3, 3) is a "
            "moving average of %K. Traders watch %K and %D together: both under 20 "
            "is oversold, both over 80 is overbought."
        ),
        params=_STOCH_PARAMS,
        compute=_stoch_d,
    )
)

CCI = register(
    IndicatorSpec(
        name="CCI",
        group="Oscillators",
        signature="CCI(period)",
        description="Commodity Channel Index",
        detail=(
            "Shows how far the typical price (high + low + close) / 3 is from its "
            "average, in units of mean deviation. High positive readings mean price "
            "is stretched above its recent average."
        ),
        params=(ParamSpec("period", "int", 20, min=1),),
        compute=_cci,
    )
)

MFI = register(
    IndicatorSpec(
        name="MFI",
        group="Oscillators",
        signature="MFI(period)",
        description="Money Flow Index",
        detail=(
            "A volume-weighted cousin of RSI. It adds volume on bars where typical "
            "price rises and subtracts it where typical price falls. The result is "
            "a 0-100 oscillator."
        ),
        params=(ParamSpec("period", "int", 14, min=1),),
        compute=_mfi,
    )
)
