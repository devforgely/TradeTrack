"""Backtest outputs: closed trades, the twelve stats, and the six chart series."""

from typing import Literal

from pydantic import BaseModel

from app.domain.strategy.ir import Action


class ClosedTrade(BaseModel):
    side: Literal["long", "short"]
    entry_time: str
    exit_time: str
    entry_price: float
    exit_price: float
    quantity: float
    pnl: float
    pnl_pct: float
    reason: Literal["signal", "stop", "target"]


class Metrics(BaseModel):
    total_return: float | None
    sharpe_ratio: float | None
    max_drawdown: float | None
    win_rate: float | None
    profit_factor: float | None
    cagr: float | None
    volatility: float | None
    exposure: float | None
    trades: int
    win: int
    loss: int
    avg_win: float | None


class PriceBar(BaseModel):
    time: str
    open: float
    high: float
    low: float
    close: float


class Marker(BaseModel):
    time: str
    action: Action
    price: float


class LinePoint(BaseModel):
    time: str
    value: float | None


class MacdPoint(BaseModel):
    time: str
    macd: float | None
    signal: float | None
    histogram: float | None


class BollingerBar(BaseModel):
    time: str
    open: float
    high: float
    low: float
    close: float
    upper: float | None
    middle: float | None
    lower: float | None


class StochPoint(BaseModel):
    time: str
    k: float | None
    d: float | None


class Charts(BaseModel):
    price: list[PriceBar]
    markers: list[Marker]
    rsi: list[LinePoint]
    macd: list[MacdPoint]
    bollinger: list[BollingerBar]
    stochastic: list[StochPoint]
    equity: list[LinePoint]


class BacktestResult(BaseModel):
    metrics: Metrics
    trades: list[ClosedTrade]
    charts: Charts
