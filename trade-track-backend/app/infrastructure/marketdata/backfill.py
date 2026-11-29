"""Backfill daily USDT spot bars from the Binance public archive and REST API.

Run with:

    uv run python -m app.infrastructure.marketdata.backfill
    uv run python -m app.infrastructure.marketdata.backfill --symbol BTCUSDT
"""

import argparse
import io
import logging
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime, timedelta

import httpx

from app.config import settings
from app.infrastructure.db.connection import connect, ensure_schema

logger = logging.getLogger(__name__)

ARCHIVE = "https://data.binance.vision/data/spot/monthly/klines"
KLINES = "https://api.binance.com/api/v3/klines"
EXCHANGE_INFO = "https://api.binance.com/api/v3/exchangeInfo"
FIRST_MONTH = date(2017, 8, 1)
USER_AGENT = "TradeTrack/0.1"

INSERT_SYMBOL = """
INSERT INTO symbols (symbol, base_asset, quote_asset, status)
VALUES (%s, %s, %s, %s)
ON CONFLICT (symbol) DO UPDATE SET
    base_asset = EXCLUDED.base_asset,
    quote_asset = EXCLUDED.quote_asset,
    status = EXCLUDED.status
"""

INSERT_BARS = """
INSERT INTO bars (symbol, timeframe, open_time, open, high, low, close, volume)
VALUES (%s, '1d', %s, %s, %s, %s, %s, %s)
ON CONFLICT (symbol, timeframe, open_time) DO UPDATE SET
    open = EXCLUDED.open,
    high = EXCLUDED.high,
    low = EXCLUDED.low,
    close = EXCLUDED.close,
    volume = EXCLUDED.volume
"""


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Backfill daily Binance USDT spot bars")
    parser.add_argument(
        "--symbol",
        action="append",
        default=[],
        help=(
            "Binance symbol such as BTCUSDT. Repeat to load several. "
            "Default: every USDT spot market."
        ),
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ensure_schema(settings.database_url)
    symbols = _symbols(set(args.symbol))
    logger.info("Loading %s symbols", len(symbols))
    with httpx.Client(
        timeout=60, follow_redirects=True, headers={"User-Agent": USER_AGENT}
    ) as client:
        for index, spec in enumerate(symbols, start=1):
            try:
                count = _load_symbol(client, spec)
            except Exception:
                logger.exception("Failed %s", spec.symbol)
                continue
            logger.info("%s/%s %s %s bars", index, len(symbols), spec.symbol, count)


class _Symbol:
    def __init__(self, symbol: str, base: str, quote: str) -> None:
        self.symbol = symbol
        self.base = base
        self.quote = quote


def _symbols(only: set[str]) -> list[_Symbol]:
    wanted = {item.replace("/", "").upper() for item in only}
    with httpx.Client(timeout=60, headers={"User-Agent": USER_AGENT}) as client:
        payload = client.get(EXCHANGE_INFO).json()
    found: list[_Symbol] = []
    for info in payload["symbols"]:
        if info.get("quoteAsset") != "USDT" or info.get("status") != "TRADING":
            continue
        if info.get("isSpotTradingAllowed") is False:
            continue
        symbol = str(info["symbol"])
        if wanted and symbol not in wanted:
            continue
        found.append(_Symbol(symbol, str(info["baseAsset"]), "USDT"))
    if wanted:
        have = {item.symbol for item in found}
        for symbol in sorted(wanted - have):
            if symbol.endswith("USDT"):
                found.append(_Symbol(symbol, symbol[: -len("USDT")], "USDT"))
    return found


def _load_symbol(client: httpx.Client, spec: _Symbol) -> int:
    with connect(settings.database_url) as conn:
        conn.execute(INSERT_SYMBOL, (spec.symbol, spec.base, spec.quote, "TRADING"))
        last = conn.execute(
            "SELECT last_bar FROM symbols WHERE symbol = %s",
            (spec.symbol,),
        ).fetchone()
    last_bar = last[0] if last and last[0] is not None else None
    start = FIRST_MONTH if last_bar is None else date(last_bar.year, last_bar.month, 1)
    today = datetime.now(UTC).date()
    last_completed = today.replace(day=1) - timedelta(days=1)
    months = list(_months(start, date(last_completed.year, last_completed.month, 1)))
    rows: list[tuple[object, ...]] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [
            pool.submit(_fetch_month, client, spec.symbol, year, month) for year, month in months
        ]
        for future in as_completed(futures):
            rows.extend(future.result())
    latest = max((row[0] for row in rows), default=None)
    gap_start = latest.date() if isinstance(latest, datetime) else last_bar
    rows.extend(_fetch_klines(client, spec.symbol, gap_start))
    kept = [row for row in rows if isinstance(row[0], datetime) and row[0].date() < today]
    return _write_bars(spec.symbol, kept)


def _months(start: date, end: date) -> list[tuple[int, int]]:
    year, month = start.year, start.month
    output: list[tuple[int, int]] = []
    while (year, month) <= (end.year, end.month):
        output.append((year, month))
        month += 1
        if month == 13:
            month = 1
            year += 1
    return output


def _fetch_month(
    client: httpx.Client, symbol: str, year: int, month: int
) -> list[tuple[object, ...]]:
    name = f"{symbol}-1d-{year}-{month:02d}.zip"
    url = f"{ARCHIVE}/{symbol}/1d/{name}"
    response = _get(client, url)
    if response is None or response.status_code == 404:
        return []
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        payload = archive.read(archive.namelist()[0]).decode("utf-8")
    return _parse_csv(payload)


def _fetch_klines(
    client: httpx.Client,
    symbol: str,
    last_bar: date | None,
) -> list[tuple[object, ...]]:
    if last_bar is None:
        start_ms = int(datetime(2017, 8, 1, tzinfo=UTC).timestamp() * 1000)
    else:
        start_ms = int(
            datetime(last_bar.year, last_bar.month, last_bar.day, tzinfo=UTC).timestamp() * 1000
        )
        start_ms += 86_400_000
    rows: list[tuple[object, ...]] = []
    while True:
        response = _get(
            client,
            KLINES,
            params={"symbol": symbol, "interval": "1d", "startTime": start_ms, "limit": 1000},
        )
        if response is None:
            break
        response.raise_for_status()
        page = response.json()
        if not page:
            break
        for item in page:
            rows.append(_row(int(item[0]), item[1], item[2], item[3], item[4], item[5]))
        start_ms = int(page[-1][0]) + 86_400_000
        if len(page) < 1000:
            break
    return rows


def _get(
    client: httpx.Client, url: str, params: dict[str, object] | None = None
) -> httpx.Response | None:
    for attempt in range(4):
        try:
            response = client.get(url, params=params)
        except httpx.HTTPError:
            time.sleep(0.5 * (attempt + 1))
            continue
        if response.status_code == 429:
            time.sleep(1 + attempt)
            continue
        if response.status_code == 404:
            return response
        return response
    return None


def _parse_csv(payload: str) -> list[tuple[object, ...]]:
    rows: list[tuple[object, ...]] = []
    for line in payload.splitlines():
        if not line or line.lower().startswith("open"):
            continue
        parts = line.split(",")
        if len(parts) < 6:
            continue
        try:
            rows.append(
                _row(int(float(parts[0])), parts[1], parts[2], parts[3], parts[4], parts[5])
            )
        except ValueError:
            continue
    return rows


def _row(
    raw_time: int,
    open_: object,
    high: object,
    low: object,
    close: object,
    volume: object,
) -> tuple[object, ...]:
    if raw_time > 10**14:
        raw_time //= 1000
    opened = datetime.fromtimestamp(raw_time / 1000, tz=UTC)
    return (opened, float(open_), float(high), float(low), float(close), float(volume))


def _write_bars(symbol: str, rows: list[tuple[object, ...]]) -> int:
    deduped: dict[datetime, tuple[object, ...]] = {}
    for row in rows:
        deduped[row[0]] = row  # type: ignore[index]
    payload = [
        (symbol, opened, open_, high, low, close, volume)
        for opened, open_, high, low, close, volume in deduped.values()
    ]
    with connect(settings.database_url) as conn:
        if payload:
            with conn.cursor() as cur:
                cur.executemany(INSERT_BARS, payload)
        conn.execute(
            """
            UPDATE symbols SET
                first_bar = (
                    SELECT MIN(open_time)::date FROM bars
                    WHERE symbol = %s AND timeframe = '1d'
                ),
                last_bar = (
                    SELECT MAX(open_time)::date FROM bars
                    WHERE symbol = %s AND timeframe = '1d'
                )
            WHERE symbol = %s
            """,
            (symbol, symbol, symbol),
        )
    return len(payload)


if __name__ == "__main__":
    main()
