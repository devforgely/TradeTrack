"""Prices and corporate actions stored for every instrument type."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal


@dataclass(frozen=True)
class Candle:
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class Adjustment:
    ex_date: date
    kind: Literal["split", "dividend", "roll"]
    factor: float
    cash: float | None
