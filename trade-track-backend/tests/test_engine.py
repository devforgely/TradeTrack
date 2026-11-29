from datetime import UTC, datetime, timedelta

import pandas as pd
import pytest

from app.domain.strategy.engine import run_backtest
from app.domain.strategy.parser import parse_script


def _frame(rows: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    return pd.DataFrame(
        {
            "time": [start + timedelta(days=index) for index in range(len(rows))],
            "open": [row[0] for row in rows],
            "high": [row[1] for row in rows],
            "low": [row[2] for row in rows],
            "close": [row[3] for row in rows],
            "volume": [1.0] * len(rows),
        }
    )


def test_stop_fills_before_target() -> None:
    result = run_backtest(
        _frame([(100, 100, 100, 100), (100, 120, 90, 100)]),
        parse_script("IF CLOSE(0) > 0 THEN BUY\nSTOPLOSS 5%\nTAKEPROFIT 10%"),
        capital=1000,
        position_size_pct=100,
    )
    trade = result.trades[0]
    assert trade.reason == "stop"
    assert trade.side == "long"
    assert trade.exit_price == pytest.approx(95)
    assert trade.pnl == pytest.approx(-50)
    assert result.metrics.trades == 1
    assert result.metrics.loss == 1
    assert result.metrics.win == 0
    assert result.metrics.total_return == pytest.approx(-5)


def test_short_target() -> None:
    result = run_backtest(
        _frame([(100, 100, 100, 100), (100, 101, 89, 95)]),
        parse_script("IF CLOSE(0) > 0 THEN SHORT\nTAKEPROFIT 10%"),
        capital=1000,
        position_size_pct=100,
    )
    trade = result.trades[0]
    assert trade.side == "short"
    assert trade.reason == "target"
    assert trade.exit_price == pytest.approx(90)
    assert trade.pnl == pytest.approx(100)
    assert result.metrics.total_return == pytest.approx(10)


def test_same_bar_sell_then_buy() -> None:
    result = run_backtest(
        _frame([(100, 100, 100, 100), (110, 110, 110, 110)]),
        parse_script("IF CLOSE(1) > 0 THEN SELL\nIF CLOSE(0) > 0 THEN BUY"),
        capital=1000,
        position_size_pct=100,
    )
    assert len(result.trades) == 1
    assert result.trades[0].entry_price == pytest.approx(100)
    assert result.trades[0].exit_price == pytest.approx(110)
    assert result.trades[0].reason == "signal"
    assert [marker.action.value for marker in result.charts.markers] == ["BUY", "SELL", "BUY"]
    assert result.charts.equity[-1].value == pytest.approx(1100)


def test_metric_and_chart_keys() -> None:
    result = run_backtest(
        _frame([(100, 101, 99, 100), (100, 102, 98, 101)]),
        parse_script("IF CLOSE(0) > 0 THEN BUY"),
        capital=1000,
        position_size_pct=50,
    )
    metrics = result.metrics.model_dump()
    for key in (
        "total_return",
        "sharpe_ratio",
        "max_drawdown",
        "win_rate",
        "profit_factor",
        "cagr",
        "volatility",
        "exposure",
        "trades",
        "win",
        "loss",
        "avg_win",
    ):
        assert key in metrics
    assert len(result.charts.price) == 2
    assert len(result.charts.rsi) == 2
    assert len(result.charts.macd) == 2
    assert len(result.charts.bollinger) == 2
    assert len(result.charts.stochastic) == 2
    assert len(result.charts.equity) == 2
