"""Run a script against stored daily bars."""

from datetime import date

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.deps import Market
from app.api.routes.strategy import script_error
from app.application.run_backtest import execute_backtest
from app.domain.strategy.errors import NoBarsError, RunConfigError, ScriptError, UnknownSymbolError

router = APIRouter(tags=["backtests"])


class RunRequest(BaseModel):
    script: str
    symbol: str
    start: date
    end: date
    capital: float = Field(gt=0)
    position_size_pct: float = Field(gt=0, le=100)


@router.post("/backtests/run", response_model=None)
def run(body: RunRequest, market: Market) -> dict[str, object] | JSONResponse:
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
