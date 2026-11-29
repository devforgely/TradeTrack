import numpy as np
import pandas as pd

from app.domain.strategy.indicators.registry import REGISTRY


def _frame(close: list[float]) -> pd.DataFrame:
    count = len(close)
    return pd.DataFrame(
        {
            "open": close,
            "high": [value + 1 for value in close],
            "low": [value - 1 for value in close],
            "close": close,
            "volume": [1.0] * count,
        }
    )


def test_close_lookback_and_sma() -> None:
    frame = _frame([1, 2, 3, 4])
    shifted = REGISTRY["CLOSE"].compute(frame, [1])
    assert np.isnan(shifted.iloc[0])
    assert shifted.iloc[1] == 1
    assert shifted.iloc[3] == 3
    average = REGISTRY["SMA"].compute(frame, [2])
    assert np.isnan(average.iloc[0])
    assert average.iloc[1] == 1.5
    assert average.iloc[3] == 3.5


def test_rsi_matches_wilder() -> None:
    rsi = REGISTRY["RSI"].compute(_frame([10, 11, 12, 11, 13]), [2])
    assert rsi.iloc[2] == 100
    assert rsi.iloc[3] == 50
    assert rsi.iloc[4] == 100 - (100 / 6)


def test_macd_histogram_is_line_minus_signal() -> None:
    close = [float(value) for value in range(1, 80)]
    frame = _frame(close)
    macd = REGISTRY["MACD"].compute(frame, [12, 26, 9])
    signal = REGISTRY["MACD_SIGNAL"].compute(frame, [12, 26, 9])
    hist = REGISTRY["MACD_HIST"].compute(frame, [12, 26, 9])
    mask = hist.notna()
    assert mask.any()
    assert np.allclose((macd - signal)[mask], hist[mask])
