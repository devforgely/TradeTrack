"""Load bars, parse a script, and run it."""

from datetime import date

import pandas as pd

from app.domain.market import Candle, MarketData
from app.domain.strategy.engine import run_backtest
from app.domain.strategy.errors import NoBarsError, RunConfigError, UnknownSymbolError
from app.domain.strategy.ir import StrategyIR
from app.domain.strategy.parser import parse_script
from app.domain.strategy.results import BacktestResult


def normalize_symbol(value: str) -> str:
    return value.replace("/", "").replace("-", "").strip().upper()


def execute_backtest(
    market: MarketData,
    script: str,
    symbol: str,
    start: date,
    end: date,
    capital: float,
    position_size_pct: float,
) -> tuple[StrategyIR, BacktestResult]:
    if capital <= 0:
        raise RunConfigError("Capital must be greater than 0")
    if position_size_pct <= 0 or position_size_pct > 100:
        raise RunConfigError("Position size must be between 0 and 100")
    if start > end:
        raise RunConfigError("Start date must be on or before the end date")
    strategy = parse_script(script)
    instrument = market.get(symbol)
    if instrument is None:
        raise UnknownSymbolError(symbol)
    candles = market.load_bars(instrument.symbol, start, end)
    if not candles:
        raise NoBarsError(instrument.display, start.isoformat(), end.isoformat())
    result = run_backtest(
        candles_to_frame(candles),
        strategy,
        capital,
        position_size_pct,
        market.periods_per_year(instrument.symbol),
    )
    return strategy, result


def candles_to_frame(candles: list[Candle]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": [candle.open_time for candle in candles],
            "open": [candle.open for candle in candles],
            "high": [candle.high for candle in candles],
            "low": [candle.low for candle in candles],
            "close": [candle.close for candle in candles],
            "volume": [candle.volume for candle in candles],
        }
    )
