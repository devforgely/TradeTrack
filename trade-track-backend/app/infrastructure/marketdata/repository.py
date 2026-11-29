"""Daily bars stored in Postgres."""

from datetime import UTC, date, datetime, time, timedelta

from app.domain.market import Candle, Instrument
from app.infrastructure.db.connection import connect


def normalize_symbol(value: str) -> str:
    return value.replace("/", "").replace("-", "").strip().upper()


class PostgresMarketData:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def search(self, query: str) -> list[Instrument]:
        needle = query.replace("/", "").replace("-", "").strip()
        like = f"%{needle}%"
        display_like = f"%{query.strip()}%"
        sql = """
            SELECT symbol, base_asset, quote_asset, first_bar, last_bar
            FROM symbols
            WHERE last_bar IS NOT NULL
              AND (
                %s = ''
                OR symbol ILIKE %s
                OR base_asset ILIKE %s
                OR (base_asset || '/' || quote_asset) ILIKE %s
              )
            ORDER BY CASE WHEN symbol = %s THEN 0 ELSE 1 END, symbol
            LIMIT 50
        """
        exact = needle.upper()
        with connect(self._database_url) as conn:
            rows = conn.execute(sql, (needle, like, like, display_like, exact)).fetchall()
        return [_instrument(row) for row in rows]

    def get(self, symbol: str) -> Instrument | None:
        key = normalize_symbol(symbol)
        sql = """
            SELECT symbol, base_asset, quote_asset, first_bar, last_bar
            FROM symbols
            WHERE symbol = %s OR (base_asset || '/' || quote_asset) = %s
        """
        with connect(self._database_url) as conn:
            row = conn.execute(sql, (key, symbol.upper())).fetchone()
        if row is None:
            return None
        return _instrument(row)

    def load_bars(self, symbol: str, start: date, end: date) -> list[Candle]:
        start_at = datetime.combine(start, time.min, tzinfo=UTC)
        end_at = datetime.combine(end + timedelta(days=1), time.min, tzinfo=UTC)
        sql = """
            SELECT open_time, open, high, low, close, volume
            FROM bars
            WHERE symbol = %s
              AND timeframe = '1d'
              AND open_time >= %s
              AND open_time < %s
            ORDER BY open_time
        """
        with connect(self._database_url) as conn:
            rows = conn.execute(sql, (normalize_symbol(symbol), start_at, end_at)).fetchall()
        return [
            Candle(
                open_time=row[0],
                open=float(row[1]),
                high=float(row[2]),
                low=float(row[3]),
                close=float(row[4]),
                volume=float(row[5]),
            )
            for row in rows
        ]

    def periods_per_year(self, symbol: str) -> int:
        instrument = self.get(symbol)
        if instrument is not None and instrument.quote_asset == "USD":
            return 252
        return 365


def _instrument(row: tuple[object, ...]) -> Instrument:
    symbol, base, quote, first_bar, last_bar = row
    return Instrument(
        symbol=str(symbol),
        base_asset=str(base),
        quote_asset=str(quote),
        display=f"{base}/{quote}",
        first_bar=first_bar if isinstance(first_bar, date) else None,
        last_bar=last_bar if isinstance(last_bar, date) else None,
    )
