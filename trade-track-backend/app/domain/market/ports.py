"""What the backtest reads and what a scrape is allowed to write."""

from datetime import date
from typing import Protocol

from app.domain.market.bars import Adjustment, Candle
from app.domain.market.instrument import Instrument


class MarketReader(Protocol):
    def search(self, query: str) -> list[Instrument]:
        """Return instruments whose symbol or display name matches the query."""

    def get(self, symbol: str) -> Instrument | None:
        """Return one instrument by ticker or display name."""

    def load_bars(self, symbol: str, start: date, end: date) -> list[Candle]:
        """Return daily candles in the inclusive date range."""

    def periods_per_year(self, symbol: str) -> int:
        """Annualization factor for Sharpe, CAGR, and volatility."""


class MarketWriter(Protocol):
    def upsert_instrument(self, instrument: Instrument) -> None:
        """Insert or update one listing and its contract details."""

    def upsert_bars(self, symbol: str, timeframe: str, candles: list[Candle]) -> None:
        """Insert or update candles for one listing."""

    def upsert_adjustments(self, symbol: str, adjustments: list[Adjustment]) -> None:
        """Insert or update corporate actions for one listing."""
