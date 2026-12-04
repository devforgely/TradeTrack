"""A listing and the contract terms that differ by instrument type."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal


def normalize_symbol(value: str) -> str:
    return value.replace("/", "").replace("-", "").strip().upper()


@dataclass(frozen=True)
class ListingRef:
    venue: str
    symbol: str


@dataclass(frozen=True)
class PairDetails:
    """Forex, commodity spot, or crypto spot."""

    base_asset: str
    quote_asset: str


@dataclass(frozen=True)
class PerpetualDetails:
    base_asset: str
    quote_asset: str
    funding_interval: timedelta


@dataclass(frozen=True)
class BondDetails:
    coupon: float | None
    maturity: date
    frequency: int | None
    day_count: str | None


@dataclass(frozen=True)
class OptionDetails:
    underlying: ListingRef
    expiry: date
    strike: float
    right_side: Literal["call", "put"]
    style: Literal["american", "european"]
    multiplier: float


@dataclass(frozen=True)
class FutureDetails:
    """A dated contract or a continuous series. Continuous series have no expiry."""

    root: str
    expiry: date | None
    multiplier: float
    tick_size: float


@dataclass(frozen=True)
class CfdDetails:
    contract_size: float
    underlying: ListingRef | None


Details = PairDetails | PerpetualDetails | BondDetails | OptionDetails | FutureDetails | CfdDetails


@dataclass(frozen=True)
class Instrument:
    """One listing on one venue. Equity, ETF, and mutual fund have no details."""

    venue: str
    symbol: str
    asset_class: str
    currency: str
    name: str | None
    calendar: str
    status: str
    first_bar: date | None
    last_bar: date | None
    figi: str | None
    sector: str | None
    industry: str | None
    listed_on: date | None
    details: Details | None = None

    @property
    def display(self) -> str:
        details = self.details
        if isinstance(details, (PairDetails, PerpetualDetails)):
            return f"{details.base_asset}/{details.quote_asset}"
        return self.symbol
