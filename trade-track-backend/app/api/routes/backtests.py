"""Run a script against stored daily bars."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from app.api.errors import script_error
from app.api.schemas import RunRequest
from app.application.run_backtest import execute_backtest
from app.domain.market import MarketReader
from app.domain.strategy.errors import NoBarsError, RunConfigError, ScriptError, UnknownSymbolError
from app.infrastructure.marketdata.repository import get_market_data

router = APIRouter(tags=["backtests"])


@router.post("/backtests/run", response_model=None)
def run(
    body: RunRequest,
    market: Annotated[MarketReader, Depends(get_market_data)],
) -> dict[str, object] | JSONResponse:
    try:
        strategy, result = execute_backtest(
            market,
            body.script,
            body.symbol,
            body.start,
            body.end,
            body.capital,
            body.position_size_pct,
        )
    except ScriptError as exc:
        return script_error(exc)
    except RunConfigError as exc:
        raise HTTPException(status_code=422, detail=exc.message) from exc
    except UnknownSymbolError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown symbol {exc.symbol}") from exc
    except NoBarsError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "ir": strategy.model_dump(by_alias=True),
        "metrics": result.metrics.model_dump(),
        "trades": [trade.model_dump() for trade in result.trades],
        "charts": result.charts.model_dump(),
    }
