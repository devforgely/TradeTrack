"""Symbol search and daily bars."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.schemas import DailyBars, MarketSymbol, SymbolSearch
from app.domain.market import MarketReader
from app.infrastructure.marketdata.repository import get_market_data

router = APIRouter(tags=["market"])


@router.get("/market/symbols")
def symbols(
    market: Annotated[MarketReader, Depends(get_market_data)],
    q: str = "",
) -> SymbolSearch:
    return SymbolSearch(symbols=[MarketSymbol.from_instrument(item) for item in market.search(q)])


@router.get("/market/bars")
def bars(
    market: Annotated[MarketReader, Depends(get_market_data)],
    symbol: str = Query(...),
    start: date = Query(...),
    end: date = Query(...),
) -> DailyBars:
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
    return DailyBars.from_candles(instrument, candles)
