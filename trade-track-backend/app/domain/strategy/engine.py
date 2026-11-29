"""Bar-by-bar backtest. Stops are checked before rules. One position at a time."""

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

import numpy as np
import pandas as pd

import app.domain.strategy.indicators  # noqa: F401
from app.domain.strategy.indicators.registry import REGISTRY
from app.domain.strategy.ir import (
    Action,
    AndExpr,
    CallExpr,
    CompareExpr,
    Expr,
    LiteralExpr,
    OrExpr,
    StrategyIR,
)
from app.domain.strategy.results import (
    BacktestResult,
    BollingerBar,
    Charts,
    ClosedTrade,
    LinePoint,
    MacdPoint,
    Marker,
    Metrics,
    PriceBar,
    StochPoint,
)

Side = Literal["long", "short"]
Reason = Literal["signal", "stop", "target"]
_CMP = {
    "gt": lambda left, right: left > right,
    "lt": lambda left, right: left < right,
    "gte": lambda left, right: left >= right,
    "lte": lambda left, right: left <= right,
    "eq": lambda left, right: left == right,
}


@dataclass
class _Position:
    side: Side
    qty: float
    entry_price: float
    entry_time: datetime
    notional: float


def run_backtest(
    frame: pd.DataFrame,
    strategy: StrategyIR,
    capital: float,
    position_size_pct: float,
    periods_per_year: int = 365,
) -> BacktestResult:
    cache = _series_cache(frame, strategy)
    cash = float(capital)
    position: _Position | None = None
    trades: list[ClosedTrade] = []
    markers: list[Marker] = []
    equity: list[float] = []
    exposed = 0

    for index in range(len(frame)):
        bar_time = _as_datetime(frame["time"].iloc[index])
        high = float(frame["high"].iloc[index])
        low = float(frame["low"].iloc[index])
        close = float(frame["close"].iloc[index])
        closed = False

        risk = _risk_exit(position, high, low, strategy)
        if risk is not None and position is not None:
            price, reason = risk
            action = Action.SELL if position.side == "long" else Action.COVER
            trades.append(_close_trade(position, price, bar_time, reason))
            cash = _cash_after_close(cash, position, price)
            markers.append(Marker(time=_stamp(bar_time), action=action, price=price))
            position = None
            closed = True

        for rule in strategy.rules:
            matched = _as_bool(_eval(rule.when, index, cache))
            chosen = rule.then if matched else rule.else_
            if chosen is None:
                continue
            outcome = _apply(chosen, close, bar_time, cash, position, position_size_pct)
            if outcome is None:
                continue
            cash, position, trade = outcome
            markers.append(Marker(time=_stamp(bar_time), action=chosen, price=close))
            if trade is not None:
                trades.append(trade)
                closed = True

        equity.append(_mark(cash, position, close))
        if position is not None or closed:
            exposed += 1

    times = [_stamp(_as_datetime(value)) for value in frame["time"]]
    return BacktestResult(
        metrics=_metrics(
            equity,
            trades,
            exposed,
            len(frame),
            capital,
            frame,
            periods_per_year,
        ),
        trades=trades,
        charts=_charts(frame, times, equity, markers),
    )


def _apply(
    action: Action,
    price: float,
    bar_time: datetime,
    cash: float,
    position: _Position | None,
    position_size_pct: float,
) -> tuple[float, _Position | None, ClosedTrade | None] | None:
    if price <= 0:
        return None
    if action == Action.BUY and position is None:
        opened = _open("long", price, bar_time, cash, position_size_pct)
        if opened is None:
            return None
        return opened[0], opened[1], None
    if action == Action.SHORT and position is None:
        opened = _open("short", price, bar_time, cash, position_size_pct)
        if opened is None:
            return None
        return opened[0], opened[1], None
    if action == Action.SELL and position is not None and position.side == "long":
        trade = _close_trade(position, price, bar_time, "signal")
        return _cash_after_close(cash, position, price), None, trade
    if action == Action.COVER and position is not None and position.side == "short":
        trade = _close_trade(position, price, bar_time, "signal")
        return _cash_after_close(cash, position, price), None, trade
    return None


def _open(
    side: Side,
    price: float,
    bar_time: datetime,
    cash: float,
    position_size_pct: float,
) -> tuple[float, _Position] | None:
    equity = cash
    notional = equity * position_size_pct / 100
    if notional <= 0:
        return None
    qty = notional / price
    if side == "long":
        cash -= notional
    else:
        cash += notional
    return cash, _Position(side, qty, price, bar_time, notional)


def _risk_exit(
    position: _Position | None,
    high: float,
    low: float,
    strategy: StrategyIR,
) -> tuple[float, Reason] | None:
    if position is None:
        return None
    stop = strategy.risk.stop_loss_pct
    take = strategy.risk.take_profit_pct
    entry = position.entry_price
    if position.side == "long":
        stop_px = entry * (1 - stop / 100) if stop is not None else None
        take_px = entry * (1 + take / 100) if take is not None else None
        hit_stop = stop_px is not None and low <= stop_px
        hit_take = take_px is not None and high >= take_px
    else:
        stop_px = entry * (1 + stop / 100) if stop is not None else None
        take_px = entry * (1 - take / 100) if take is not None else None
        hit_stop = stop_px is not None and high >= stop_px
        hit_take = take_px is not None and low <= take_px
    if hit_stop and stop_px is not None:
        return stop_px, "stop"
    if hit_take and take_px is not None:
        return take_px, "target"
    return None


def _close_trade(
    position: _Position, price: float, bar_time: datetime, reason: Reason
) -> ClosedTrade:
    if position.side == "long":
        pnl = position.qty * (price - position.entry_price)
    else:
        pnl = position.qty * (position.entry_price - price)
    pnl_pct = pnl / position.notional * 100 if position.notional else 0.0
    return ClosedTrade(
        side=position.side,
        entry_time=_stamp(position.entry_time),
        exit_time=_stamp(bar_time),
        entry_price=position.entry_price,
        exit_price=price,
        quantity=position.qty,
        pnl=pnl,
        pnl_pct=pnl_pct,
        reason=reason,
    )


def _cash_after_close(cash: float, position: _Position, price: float) -> float:
    if position.side == "long":
        return cash + position.qty * price
    return cash - position.qty * price


def _mark(cash: float, position: _Position | None, price: float) -> float:
    if position is None:
        return cash
    if position.side == "long":
        return cash + position.qty * price
    return cash - position.qty * price


def _series_cache(
    frame: pd.DataFrame, strategy: StrategyIR
) -> dict[tuple[str, tuple[float, ...]], np.ndarray]:
    cache: dict[tuple[str, tuple[float, ...]], np.ndarray] = {}
    for rule in strategy.rules:
        for call in _calls(rule.when):
            key = (call.name, tuple(call.args))
            if key not in cache:
                cache[key] = REGISTRY[call.name].compute(frame, call.args).to_numpy(dtype=float)
    return cache


def _calls(expr: Expr) -> list[CallExpr]:
    if isinstance(expr, CallExpr):
        return [expr]
    if isinstance(expr, CompareExpr):
        return _calls(expr.left) + _calls(expr.right)
    if isinstance(expr, AndExpr | OrExpr):
        return [call for arg in expr.args for call in _calls(arg)]
    return []


def _eval(
    expr: Expr, index: int, cache: dict[tuple[str, tuple[float, ...]], np.ndarray]
) -> float | bool:
    if isinstance(expr, CallExpr):
        return float(cache[(expr.name, tuple(expr.args))][index])
    if isinstance(expr, LiteralExpr):
        return expr.value
    if isinstance(expr, CompareExpr):
        left = _eval(expr.left, index, cache)
        right = _eval(expr.right, index, cache)
        if _missing(left) or _missing(right):
            return False
        return bool(_CMP[expr.op](float(left), float(right)))
    if isinstance(expr, AndExpr):
        return all(_as_bool(_eval(arg, index, cache)) for arg in expr.args)
    if isinstance(expr, OrExpr):
        return any(_as_bool(_eval(arg, index, cache)) for arg in expr.args)
    return False


def _as_bool(value: float | bool) -> bool:
    if isinstance(value, bool):
        return value
    if _missing(value):
        return False
    return float(value) != 0.0


def _missing(value: float | bool) -> bool:
    return isinstance(value, float) and math.isnan(value)


def _metrics(
    equity: list[float],
    trades: list[ClosedTrade],
    exposed: int,
    bars: int,
    capital: float,
    frame: pd.DataFrame,
    periods_per_year: int,
) -> Metrics:
    ending = equity[-1] if equity else capital
    total_return = ((ending / capital) - 1) * 100 if capital else None
    wins = [trade for trade in trades if trade.pnl > 0]
    losses = [trade for trade in trades if trade.pnl < 0]
    gross_win = sum(trade.pnl for trade in wins)
    gross_loss = abs(sum(trade.pnl for trade in losses))
    returns = _returns(equity)
    sharpe = None
    volatility = None
    if len(returns) >= 2:
        std = float(np.std(returns, ddof=1))
        if std > 0 and math.isfinite(std):
            mean = float(np.mean(returns))
            sharpe = mean / std * math.sqrt(periods_per_year)
            volatility = std * math.sqrt(periods_per_year) * 100
    return Metrics(
        total_return=_finite(total_return),
        sharpe_ratio=_finite(sharpe),
        max_drawdown=_finite(_max_drawdown(equity)),
        win_rate=(len(wins) / len(trades) * 100) if trades else None,
        profit_factor=(gross_win / gross_loss) if gross_loss else None,
        cagr=_finite(_cagr(capital, ending, frame, periods_per_year)),
        volatility=_finite(volatility),
        exposure=(exposed / bars * 100) if bars else None,
        trades=len(trades),
        win=len(wins),
        loss=len(losses),
        avg_win=(sum(trade.pnl_pct for trade in wins) / len(wins)) if wins else None,
    )


def _returns(equity: list[float]) -> np.ndarray:
    if len(equity) < 2:
        return np.array([])
    values = np.asarray(equity, dtype=float)
    previous = values[:-1]
    change = np.diff(values)
    valid = previous != 0
    return change[valid] / previous[valid]


def _max_drawdown(equity: list[float]) -> float | None:
    if not equity:
        return None
    peak = equity[0]
    worst = 0.0
    for value in equity:
        if value > peak:
            peak = value
        if peak > 0:
            worst = min(worst, (value - peak) / peak)
    return worst * 100


def _cagr(
    capital: float, ending: float, frame: pd.DataFrame, periods_per_year: int
) -> float | None:
    if capital <= 0 or ending <= 0 or frame.empty:
        return None
    start = _as_datetime(frame["time"].iloc[0])
    end = _as_datetime(frame["time"].iloc[-1])
    span_days = (end - start).total_seconds() / 86400
    if span_days <= 0:
        return None
    return ((ending / capital) ** (periods_per_year / span_days) - 1) * 100


def _charts(
    frame: pd.DataFrame,
    times: list[str],
    equity: list[float],
    markers: list[Marker],
) -> Charts:
    rsi = _column(frame, "RSI", [14])
    macd, signal, hist = (
        _column(frame, name, [12, 26, 9]) for name in ("MACD", "MACD_SIGNAL", "MACD_HIST")
    )
    upper = _column(frame, "BB_UPPER", [20, 2])
    middle = _column(frame, "BB_MIDDLE", [20])
    lower = _column(frame, "BB_LOWER", [20, 2])
    k_line = _column(frame, "STOCH_K", [14, 3, 3])
    d_line = _column(frame, "STOCH_D", [14, 3, 3])
    price: list[PriceBar] = []
    bands: list[BollingerBar] = []
    for index, time in enumerate(times):
        open_ = float(frame["open"].iloc[index])
        high = float(frame["high"].iloc[index])
        low = float(frame["low"].iloc[index])
        close = float(frame["close"].iloc[index])
        price.append(PriceBar(time=time, open=open_, high=high, low=low, close=close))
        bands.append(
            BollingerBar(
                time=time,
                open=open_,
                high=high,
                low=low,
                close=close,
                upper=_optional(upper[index]),
                middle=_optional(middle[index]),
                lower=_optional(lower[index]),
            )
        )
    return Charts(
        price=price,
        markers=markers,
        rsi=[LinePoint(time=time, value=_optional(rsi[index])) for index, time in enumerate(times)],
        macd=[
            MacdPoint(
                time=time,
                macd=_optional(macd[index]),
                signal=_optional(signal[index]),
                histogram=_optional(hist[index]),
            )
            for index, time in enumerate(times)
        ],
        bollinger=bands,
        stochastic=[
            StochPoint(time=time, k=_optional(k_line[index]), d=_optional(d_line[index]))
            for index, time in enumerate(times)
        ],
        equity=[
            LinePoint(time=time, value=value) for time, value in zip(times, equity, strict=True)
        ],
    )


def _column(frame: pd.DataFrame, name: str, args: list[float]) -> np.ndarray:
    return REGISTRY[name].compute(frame, args).to_numpy(dtype=float)


def _optional(value: float) -> float | None:
    number = float(value)
    if math.isnan(number):
        return None
    return number


def _finite(value: float | None) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return float(value)


def _as_datetime(value: object) -> datetime:
    if isinstance(value, pd.Timestamp):
        parsed = value.to_pydatetime()
    elif isinstance(value, datetime):
        parsed = value
    else:
        raise TypeError(f"Expected a timestamp, got {type(value).__name__}")
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _stamp(value: datetime) -> str:
    return value.astimezone(UTC).date().isoformat()
