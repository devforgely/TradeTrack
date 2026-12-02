"""Daily bars stored in Postgres."""

from datetime import UTC, date, datetime, time, timedelta

from app.domain.market import Candle, Instrument
from app.infrastructure.db.connection import connect

_PAIR_CLASSES = {"crypto_spot", "crypto_perpetual", "forex", "commodity_spot"}

_FROM = """
    FROM instruments i
    LEFT JOIN pair_listings p ON p.instrument_id = i.id
"""

_SELECT = """
    SELECT
        i.venue,
        i.symbol,
        i.asset_class,
        i.currency,
        i.name,
        i.calendar,
        i.status,
        i.first_bar,
        i.last_bar,
        i.figi,
        i.sector,
        i.industry,
        i.listed_on,
        p.base_asset,
        p.quote_asset
""" + _FROM

_MATCH = """
    i.symbol = %s
    OR upper(i.name) = %s
    OR (p.base_asset || '/' || p.quote_asset) = %s
"""


def normalize_symbol(value: str) -> str:
    return value.replace("/", "").replace("-", "").strip().upper()


class PostgresMarketData:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def search(self, query: str) -> list[Instrument]:
        needle = query.replace("/", "").replace("-", "").strip()
        like = f"%{needle}%"
        display_like = f"%{query.strip()}%"
        sql = (
            _SELECT
            + """
            WHERE i.last_bar IS NOT NULL
              AND (
                %s = ''
                OR i.symbol ILIKE %s
                OR i.name ILIKE %s
                OR i.figi ILIKE %s
                OR p.base_asset ILIKE %s
                OR (p.base_asset || '/' || p.quote_asset) ILIKE %s
              )
            ORDER BY CASE WHEN i.symbol = %s THEN 0 ELSE 1 END, i.symbol
            LIMIT 50
            """
        )
        exact = needle.upper()
        with connect(self._database_url) as conn:
            rows = conn.execute(
                sql,
                (needle, like, display_like, like, like, display_like, exact),
            ).fetchall()
        return [_instrument(row) for row in rows]

    def get(self, symbol: str) -> Instrument | None:
        key = normalize_symbol(symbol)
        name = symbol.strip().upper()
        sql = _SELECT + " WHERE " + _MATCH + " ORDER BY i.symbol LIMIT 1"
        with connect(self._database_url) as conn:
            row = conn.execute(sql, (key, name, name)).fetchone()
        if row is None:
            return None
        return _instrument(row)

    def load_bars(self, symbol: str, start: date, end: date) -> list[Candle]:
        start_at = datetime.combine(start, time.min, tzinfo=UTC)
        end_at = datetime.combine(end + timedelta(days=1), time.min, tzinfo=UTC)
        key = normalize_symbol(symbol)
        name = symbol.strip().upper()
        sql = f"""
            SELECT b.open_time, b.open, b.high, b.low, b.close, b.volume
            FROM bars b
            WHERE b.instrument_id = (
                SELECT i.id
                {_FROM}
                WHERE {_MATCH}
                ORDER BY i.symbol
                LIMIT 1
            )
              AND b.timeframe = '1d'
              AND b.open_time >= %s
              AND b.open_time < %s
            ORDER BY b.open_time
        """
        with connect(self._database_url) as conn:
            rows = conn.execute(sql, (key, name, name, start_at, end_at)).fetchall()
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
        if instrument is not None and instrument.calendar == "us_equity":
            return 252
        return 365


def _instrument(row: tuple[object, ...]) -> Instrument:
    (
        venue,
        symbol,
        asset_class,
        currency,
        name,
        calendar,
        status,
        first_bar,
        last_bar,
        figi,
        sector,
        industry,
        listed_on,
        base_asset,
        quote_asset,
    ) = row
    return Instrument(
        venue=str(venue),
        symbol=str(symbol),
        asset_class=str(asset_class),
        currency=str(currency),
        name=_text(name),
        calendar=str(calendar),
        status=str(status),
        display=_display(str(asset_class), str(symbol), _text(base_asset), _text(quote_asset)),
        first_bar=_as_date(first_bar),
        last_bar=_as_date(last_bar),
        figi=_text(figi),
        sector=_text(sector),
        industry=_text(industry),
        listed_on=_as_date(listed_on),
        base_asset=_text(base_asset),
        quote_asset=_text(quote_asset),
    )


def _display(
    asset_class: str,
    symbol: str,
    base: str | None,
    quote: str | None,
) -> str:
    if asset_class in _PAIR_CLASSES and base and quote:
        return f"{base}/{quote}"
    return symbol


def _text(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _as_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return None
