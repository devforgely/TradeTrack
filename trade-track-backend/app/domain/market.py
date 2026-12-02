"""Market data the backtest reads. Storage lives in infrastructure."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol


@dataclass(frozen=True)
class Instrument:
    venue: str
    symbol: str
    asset_class: str
    currency: str
    name: str | None
    calendar: str
    status: str
    display: str
    first_bar: date | None
    last_bar: date | None
    figi: str | None
    sector: str | None
    industry: str | None
    listed_on: date | None
    base_asset: str | None
    quote_asset: str | None


@dataclass(frozen=True)
class Candle:
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class MarketData(Protocol):
    def search(self, query: str) -> list[Instrument]:
        """Return instruments whose symbol or display name matches the query."""

    def get(self, symbol: str) -> Instrument | None:
        """Return one instrument by ticker or display name."""

    def load_bars(self, symbol: str, start: date, end: date) -> list[Candle]:
        """Return daily candles in the inclusive date range."""

    def periods_per_year(self, symbol: str) -> int:
        """Annualization factor for Sharpe, CAGR, and volatility."""
