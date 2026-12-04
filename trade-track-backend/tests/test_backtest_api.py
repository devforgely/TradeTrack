from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.domain.market import Candle, Instrument, PairDetails
from app.infrastructure.marketdata.repository import get_market_data
from app.main import app

START = datetime(2024, 1, 1, tzinfo=UTC)


class MemoryMarket:
    def __init__(self) -> None:
        self.instrument = Instrument(
            venue="binance",
            symbol="BTCUSDT",
            asset_class="crypto_spot",
            currency="USDT",
            name="Bitcoin / Tether",
            calendar="crypto_24_7",
            status="TRADING",
            first_bar=START.date(),
            last_bar=(START + timedelta(days=39)).date(),
            figi=None,
            sector=None,
            industry=None,
            listed_on=None,
            details=PairDetails(base_asset="BTC", quote_asset="USDT"),
        )
        self.candles = [
            Candle(
                open_time=START + timedelta(days=index),
                open=100 + index,
                high=102 + index,
                low=99 + index,
                close=101 + index,
                volume=10 + index,
            )
            for index in range(40)
        ]

    def search(self, query: str) -> list[Instrument]:
        compact = query.replace("/", "").lower()
        if compact and compact not in self.instrument.symbol.lower() and compact not in "btc":
            return []
        return [self.instrument]

    def get(self, symbol: str) -> Instrument | None:
        key = symbol.replace("/", "").upper()
        if key in {self.instrument.symbol, self.instrument.display.upper()}:
            return self.instrument
        return None

    def load_bars(self, symbol: str, start, end) -> list[Candle]:
        del symbol
        return [candle for candle in self.candles if start <= candle.open_time.date() <= end]

    def periods_per_year(self, symbol: str) -> int:
        del symbol
        return 365


def test_run_returns_metrics_and_charts() -> None:
    market = MemoryMarket()
    app.dependency_overrides[get_market_data] = lambda: market
    client = TestClient(app)
    try:
        response = client.post(
            "/backtests/run",
            json={
                "script": "IF CLOSE(0) > 0 THEN BUY\nSTOPLOSS 50%\nTAKEPROFIT 50%",
                "symbol": "BTC/USDT",
                "start": "2024-01-01",
                "end": "2024-02-09",
                "capital": 10000,
                "position_size_pct": 100,
            },
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    body = response.json()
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
        assert key in body["metrics"]
    charts = body["charts"]
    assert len(charts["price"]) == 40
    assert len(charts["rsi"]) == 40
    assert len(charts["macd"]) == 40
    assert len(charts["bollinger"]) == 40
    assert len(charts["stochastic"]) == 40
    assert len(charts["equity"]) == 40


def test_symbols_search() -> None:
    app.dependency_overrides[get_market_data] = lambda: MemoryMarket()
    client = TestClient(app)
    try:
        response = client.get("/market/symbols", params={"q": "BTC"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    symbol = response.json()["symbols"][0]
    assert symbol["display"] == "BTC/USDT"
    assert symbol["base_asset"] == "BTC"
    assert symbol["quote_asset"] == "USDT"


def test_parse_error_has_a_line() -> None:
    client = TestClient(app)
    response = client.post("/strategy/parse", json={"script": "IF FOO(1) > 1 THEN BUY"})
    assert response.status_code == 422
    assert response.json()["errors"][0]["line"] == 1
