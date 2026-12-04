"""Daily bars stored in Postgres."""

from datetime import UTC, date, datetime, time, timedelta

from psycopg.rows import dict_row

from app.config import settings
from app.domain.market import Candle, Instrument, MarketReader, normalize_symbol
from app.infrastructure.db.connection import connect
from app.infrastructure.marketdata.mapping import instrument_from_row

_FROM = """
    FROM instruments i
    LEFT JOIN pair_listings p ON p.instrument_id = i.id
    LEFT JOIN perpetual_contracts perp ON perp.instrument_id = i.id
    LEFT JOIN bond_issues bond ON bond.instrument_id = i.id
    LEFT JOIN option_contracts opt ON opt.instrument_id = i.id
    LEFT JOIN instruments und ON und.id = opt.underlying_id
    LEFT JOIN future_contracts fut ON fut.instrument_id = i.id
    LEFT JOIN cfd_contracts cfd ON cfd.instrument_id = i.id
    LEFT JOIN instruments cfd_und ON cfd_und.id = cfd.underlying_id
"""

_SELECT = (
    """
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
        p.base_asset AS pair_base,
        p.quote_asset AS pair_quote,
        perp.base_asset AS perp_base,
        perp.quote_asset AS perp_quote,
        perp.funding_interval,
        bond.coupon,
        bond.maturity,
        bond.frequency,
        bond.day_count,
        opt.expiry AS option_expiry,
        opt.strike,
        opt.right_side,
        opt.style,
        opt.multiplier AS option_multiplier,
        und.venue AS underlying_venue,
        und.symbol AS underlying_symbol,
        fut.root,
        fut.expiry AS future_expiry,
        fut.multiplier AS future_multiplier,
        fut.tick_size,
        cfd.contract_size,
        cfd_und.venue AS cfd_underlying_venue,
        cfd_und.symbol AS cfd_underlying_symbol
"""
    + _FROM
)

_MATCH = """
    i.symbol = %s
    OR upper(i.name) = %s
    OR (p.base_asset || '/' || p.quote_asset) = %s
    OR (perp.base_asset || '/' || perp.quote_asset) = %s
"""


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
                OR perp.base_asset ILIKE %s
                OR (p.base_asset || '/' || p.quote_asset) ILIKE %s
                OR (perp.base_asset || '/' || perp.quote_asset) ILIKE %s
              )
            ORDER BY CASE WHEN i.symbol = %s THEN 0 ELSE 1 END, i.symbol
            LIMIT 50
            """
        )
        exact = needle.upper()
        rows = self._fetch(
            sql,
            (
                needle,
                like,
                display_like,
                like,
                like,
                like,
                display_like,
                display_like,
                exact,
            ),
        )
        return [instrument_from_row(row) for row in rows]

    def get(self, symbol: str) -> Instrument | None:
        key = normalize_symbol(symbol)
        name = symbol.strip().upper()
        sql = _SELECT + " WHERE " + _MATCH + " ORDER BY i.symbol LIMIT 1"
        rows = self._fetch(sql, (key, name, name, name))
        if not rows:
            return None
        return instrument_from_row(rows[0])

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
            rows = conn.execute(sql, (key, name, name, name, start_at, end_at)).fetchall()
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

    def _fetch(self, sql: str, params: tuple[object, ...]) -> list[dict[str, object]]:
        with connect(self._database_url) as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(sql, params)
                return list(cur.fetchall())


def get_market_data() -> MarketReader:
    return PostgresMarketData(settings.database_url)
