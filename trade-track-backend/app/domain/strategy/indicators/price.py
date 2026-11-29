"""Price lookbacks. The offset is bars ago, and 0 is the current bar."""

import pandas as pd

from app.domain.strategy.indicators.registry import IndicatorSpec, ParamSpec, register, series

_COPY = {
    "OPEN": (
        "Open price, n bars ago (0 = current)",
        "The first price of the bar. OPEN(0) is this bar. OPEN(1) is the previous bar.",
    ),
    "HIGH": (
        "High price, n bars ago",
        "The highest price reached during the bar.",
    ),
    "LOW": (
        "Low price, n bars ago",
        "The lowest price during the bar.",
    ),
    "CLOSE": (
        "Close price, n bars ago (0 = current)",
        "The last price of the bar. Most indicators in this language are built from close.",
    ),
    "VOLUME": (
        "Volume, n bars ago",
        "How much was traded. A higher number means more activity.",
    ),
}


def _shift(column: str) -> IndicatorSpec:
    name = column.upper()
    description, detail = _COPY[name]

    def compute(frame: pd.DataFrame, args: list[float]) -> pd.Series:
        return series(frame[column].shift(int(args[0])), frame.index)

    return register(
        IndicatorSpec(
            name=name,
            group="Price",
            signature=f"{name}(n)",
            description=description,
            detail=detail,
            params=(ParamSpec("n", "int", 0, min=0),),
            compute=compute,
        )
    )


OPEN = _shift("open")
HIGH = _shift("high")
LOW = _shift("low")
CLOSE = _shift("close")
VOLUME = _shift("volume")
