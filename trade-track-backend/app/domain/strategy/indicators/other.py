"""ATR, ADX, and on-balance volume."""

import numpy as np
import pandas as pd

from app.domain.strategy.indicators.registry import IndicatorSpec, ParamSpec, register, series
from app.domain.strategy.indicators.smoothing import wilder


def _true_range(frame: pd.DataFrame) -> np.ndarray:
    high = frame["high"].to_numpy(dtype=float)
    low = frame["low"].to_numpy(dtype=float)
    close = frame["close"].to_numpy(dtype=float)
    prev_close = np.roll(close, 1)
    prev_close[0] = np.nan
    ranges = np.vstack(
        [
            high - low,
            np.abs(high - prev_close),
            np.abs(low - prev_close),
        ]
    )
    tr = np.nanmax(ranges, axis=0)
    tr[0] = high[0] - low[0]
    return tr


def _atr(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    return series(wilder(_true_range(frame), int(args[0])), frame.index)


def _adx(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    period = int(args[0])
    high = frame["high"].to_numpy(dtype=float)
    low = frame["low"].to_numpy(dtype=float)
    up = np.diff(high, prepend=np.nan)
    down = -np.diff(low, prepend=np.nan)
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    plus_dm[0] = np.nan
    minus_dm[0] = np.nan
    tr = wilder(_true_range(frame), period)
    plus_di = np.divide(
        100 * wilder(plus_dm, period), tr, out=np.full(len(tr), np.nan), where=tr > 0
    )
    minus_di = np.divide(
        100 * wilder(minus_dm, period),
        tr,
        out=np.full(len(tr), np.nan),
        where=tr > 0,
    )
    denom = plus_di + minus_di
    dx = np.where(denom == 0, np.nan, 100 * np.abs(plus_di - minus_di) / denom)
    dx = np.where(np.isnan(tr), np.nan, dx)
    return series(wilder(dx, period), frame.index)


def _obv(frame: pd.DataFrame, args: list[float]) -> pd.Series:
    del args
    close = frame["close"].to_numpy(dtype=float)
    volume = frame["volume"].to_numpy(dtype=float)
    change = np.sign(np.diff(close, prepend=close[0]))
    change[0] = 0
    return series(np.cumsum(change * volume), frame.index)


ATR = register(
    IndicatorSpec(
        name="ATR",
        group="Other",
        signature="ATR(period)",
        description="Average True Range",
        detail=(
            "The Wilder average of true range. True range is the largest of the "
            "bar's high-low range, the gap from the previous close to the high, "
            "and the gap from the previous close to the low. Larger ATR means "
            "wider bars."
        ),
        params=(ParamSpec("period", "int", 14, min=1),),
        compute=_atr,
    )
)

ADX = register(
    IndicatorSpec(
        name="ADX",
        group="Other",
        signature="ADX(period)",
        description="Average Directional Index",
        detail=(
            "A 0-100 reading of trend strength, not direction. It is the smoothed "
            "absolute difference between the positive and negative directional "
            "indexes. Rising ADX means the trend is getting stronger."
        ),
        params=(ParamSpec("period", "int", 14, min=1),),
        compute=_adx,
    )
)

OBV = register(
    IndicatorSpec(
        name="OBV",
        group="Other",
        signature="OBV()",
        description="On-Balance Volume",
        detail=(
            "A running total of volume. Volume is added when the close rises and "
            "subtracted when the close falls. It shows whether volume is confirming "
            "the price move."
        ),
        params=(),
        compute=_obv,
    )
)
