"""Symbol search and daily bars."""

from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import Market
from app.domain.market import Instrument

router = APIRouter(tags=["market"])


def _public(item: Instrument) -> dict[str, object]:
    return {
        "venue": item.venue,
        "symbol": item.symbol,
        "display": item.display,
        "name": item.name,
        "asset_class": item.asset_class,
        "currency": item.currency,
        "calendar": item.calendar,
        "status": item.status,
        "figi": item.figi,
        "sector": item.sector,
        "industry": item.industry,
        "listed_on": item.listed_on.isoformat() if item.listed_on else None,
        "base_asset": item.base_asset,
        "quote_asset": item.quote_asset,
        "first_bar": item.first_bar.isoformat() if item.first_bar else None,
        "last_bar": item.last_bar.isoformat() if item.last_bar else None,
    }


@router.get("/market/symbols")
def symbols(market: Market, q: str = "") -> dict[str, object]:
    return {"symbols": [_public(item) for item in market.search(q)]}


@router.get("/market/bars")
def bars(
    market: Market,
    symbol: str = Query(...),
    start: date = Query(...),
    end: date = Query(...),
) -> dict[str, object]:
    instrument = market.get(symbol)
    if instrument is None:
        raise HTTPException(status_code=404, detail=f"Unknown symbol {symbol}")
    candles = market.load_bars(instrument.symbol, start, end)
    if not candles:
        raise HTTPException(
            status_code=422,
            detail=(
                f"No bars for {instrument.display} between "
                f"{start.isoformat()} and {end.isoformat()}"
            ),
        )
    return {
        "symbol": instrument.symbol,
        "display": instrument.display,
        "bars": [
            {
                "time": candle.open_time.date().isoformat(),
                "open": candle.open,
                "high": candle.high,
                "low": candle.low,
                "close": candle.close,
                "volume": candle.volume,
            }
            for candle in candles
        ],
    }
