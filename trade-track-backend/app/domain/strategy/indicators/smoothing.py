"""Shared series helpers for indicators."""

import numpy as np


def wilder(values: np.ndarray, period: int) -> np.ndarray:
    """Wilder smoothing. The seed is the mean of the first `period` finite values."""
    out = np.full(len(values), np.nan, dtype=float)
    if period < 1:
        return out
    finite = np.flatnonzero(~np.isnan(values))
    if len(finite) < period:
        return out
    seed_at = int(finite[period - 1])
    prev = float(np.mean(values[finite[:period]]))
    out[seed_at] = prev
    for index in range(seed_at + 1, len(values)):
        value = values[index]
        if np.isnan(value) or np.isnan(prev):
            prev = np.nan
            continue
        prev = (prev * (period - 1) + float(value)) / period
        out[index] = prev
    return out


def ema(values: np.ndarray, period: int) -> np.ndarray:
    """EMA seeded with the SMA of the first `period` finite values."""
    out = np.full(len(values), np.nan, dtype=float)
    if period < 1:
        return out
    finite = ~np.isnan(values)
    run = 0
    start: int | None = None
    for index, ok in enumerate(finite):
        run = run + 1 if ok else 0
        if run >= period:
            start = index
            break
    if start is None:
        return out
    window_start = start - period + 1
    alpha = 2 / (period + 1)
    prev = float(np.mean(values[window_start : start + 1]))
    out[start] = prev
    for index in range(start + 1, len(values)):
        value = values[index]
        if np.isnan(value) or np.isnan(prev):
            prev = np.nan
            continue
        prev = alpha * float(value) + (1 - alpha) * prev
        out[index] = prev
    return out
