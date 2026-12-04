"""Market search and bar payloads."""

from datetime import date
from typing import Self

from pydantic import BaseModel

from app.domain.market import Candle, Instrument, PairDetails, PerpetualDetails


class MarketSymbol(BaseModel):
    venue: str
    symbol: str
    display: str
    name: str | None
    asset_class: str
    currency: str
    calendar: str
    status: str
    figi: str | None
    sector: str | None
    industry: str | None
    listed_on: date | None
    base_asset: str | None
    quote_asset: str | None
    first_bar: date | None
    last_bar: date | None

    @classmethod
    def from_instrument(cls, item: Instrument) -> Self:
        base_asset = None
        quote_asset = None
        if isinstance(item.details, (PairDetails, PerpetualDetails)):
            base_asset = item.details.base_asset
            quote_asset = item.details.quote_asset
        return cls(
            venue=item.venue,
            symbol=item.symbol,
            display=item.display,
            name=item.name,
            asset_class=item.asset_class,
            currency=item.currency,
            calendar=item.calendar,
            status=item.status,
            figi=item.figi,
            sector=item.sector,
            industry=item.industry,
            listed_on=item.listed_on,
            base_asset=base_asset,
            quote_asset=quote_asset,
            first_bar=item.first_bar,
            last_bar=item.last_bar,
        )


class SymbolSearch(BaseModel):
    symbols: list[MarketSymbol]


class DailyBar(BaseModel):
    time: date
    open: float
    high: float
    low: float
    close: float
    volume: float


class DailyBars(BaseModel):
    symbol: str
    display: str
    bars: list[DailyBar]

    @classmethod
    def from_candles(cls, instrument: Instrument, candles: list[Candle]) -> Self:
        return cls(
            symbol=instrument.symbol,
            display=instrument.display,
            bars=[
                DailyBar(
                    time=candle.open_time.date(),
                    open=candle.open,
                    high=candle.high,
                    low=candle.low,
                    close=candle.close,
                    volume=candle.volume,
                )
                for candle in candles
            ],
        )
