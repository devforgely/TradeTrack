"""HTTP dependencies."""

from typing import Annotated

from fastapi import Depends

from app.config import settings
from app.domain.market import MarketData
from app.infrastructure.marketdata.repository import PostgresMarketData


def get_market_data() -> MarketData:
    return PostgresMarketData(settings.database_url)


Market = Annotated[MarketData, Depends(get_market_data)]
