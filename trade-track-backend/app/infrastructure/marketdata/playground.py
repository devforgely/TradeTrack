"""Load daily US equity bars from the Quant Playground market-data API.

The symbol list is the playground ticker menu (201 names, including the ones
behind "+151 more"). Each request covers 2016 through 2024.

    uv run python -m app.infrastructure.marketdata.playground
"""

import argparse
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime

import httpx

from app.config import settings
from app.infrastructure.db.connection import connect, ensure_schema

logger = logging.getLogger(__name__)

API = "https://quant-website-two.vercel.app/api/market-data"
USER_AGENT = "TradeTrack/0.1"
TICKERS = """
SPY QQQ DIA IWM VTI VOO AAPL MSFT GOOGL GOOG AMZN NVDA META TSLA AVGO ORCL AMD
INTC CRM ADBE NFLX CSCO IBM NOW QCOM TXN AMAT MU LRCX KLAC SNPS CDNS ADI MRVL
PANW CRWD ZS DDOG SNOW PLTR NET TEAM WDAY OKTA ZM SHOP JPM BAC WFC GS MS C BLK
SCHW AXP USB PNC TFC COF CME ICE MCO SPGI AON MMC CB UNH JNJ LLY PFE ABBV MRK
TMO ABT DHR BMY AMGN GILD REGN VRTX ISRG MDT SYK BSX ELV CI WMT COST HD MCD NKE
SBUX TGT LOW TJX BKNG MAR HLT YUM DPZ CMG ORLY AZO ROST DG DLTR PG KO PEP PM MO
MDLZ CL EL KMB GIS XOM CVX COP EOG SLB MPC PSX VLO OXY HAL DVN HES FANG PXD BKR
KMI WMB OKE LNG ET CAT DE UNP HON GE RTX BA LMT NOC GD MMM EMR ITW ETN ROK PH
PCAR CTAS WM RSG LIN APD SHW ECL DD DOW FCX NEM NUE VMC PLD AMT CCI EQIX SPG PSA
O WELL DLR AVB NEE DUK SO D AEP EXC SRE XEL ED WEC VZ T TMUS CMCSA CHTR COIN SQ
PYPL V MA ADP INTU FIS FISV GPN
""".split()

INSERT_SYMBOL = """
INSERT INTO symbols (symbol, base_asset, quote_asset, status)
VALUES (%s, %s, 'USD', 'TRADING')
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
    parser = argparse.ArgumentParser(description="Load Quant Playground daily bars for 2016-2024")
    parser.add_argument(
        "--symbol",
        action="append",
        default=[],
        help="Ticker to load. Repeat to load several. Default: the full playground list.",
    )
    args = parser.parse_args(argv)
    symbols = [item.upper() for item in args.symbol] or TICKERS
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ensure_schema(settings.database_url)
    logger.info("Loading %s symbols for 2016-2024", len(symbols))
    failures: list[str] = []
    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(timeout=60, follow_redirects=True, headers=headers) as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {pool.submit(_fetch, client, symbol): symbol for symbol in symbols}
            for index, future in enumerate(as_completed(futures), start=1):
                symbol = futures[future]
                try:
                    rows = future.result()
                except Exception:
                    logger.exception("Failed %s", symbol)
                    failures.append(symbol)
                    continue
                stored = _write(symbol, rows)
                logger.info("%s/%s %s %s bars", index, len(symbols), symbol, stored)
    if failures:
        logger.warning("Failed symbols: %s", ", ".join(failures))


def _fetch(client: httpx.Client, symbol: str) -> list[tuple[object, ...]]:
    params = {"symbol": symbol, "interval": "1d", "startYear": 2016, "endYear": 2024}
    response: httpx.Response | None = None
    for attempt in range(6):
        response = client.get(API, params=params)
        if response.status_code == 429:
            time.sleep(2 + attempt * 2)
            continue
        if response.status_code >= 500:
            return _fetch_by_year(client, symbol)
        response.raise_for_status()
        break
    else:
        if response is not None:
            response.raise_for_status()
    assert response is not None
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError(f"{symbol} did not return a bar list")
    rows: dict[datetime, tuple[object, ...]] = {}
    for item in payload:
        opened = datetime.fromtimestamp(int(item["t"]) / 1000, tz=UTC)
        rows[opened] = (
            opened,
            float(item["o"]),
            float(item["h"]),
            float(item["l"]),
            float(item["c"]),
            float(item["v"]),
        )
    return list(rows.values())


def _fetch_by_year(client: httpx.Client, symbol: str) -> list[tuple[object, ...]]:
    rows: dict[datetime, tuple[object, ...]] = {}
    for year in range(2016, 2025):
        response = client.get(
            API,
            params={"symbol": symbol, "interval": "1d", "startYear": year, "endYear": year},
        )
        if response.status_code == 429:
            time.sleep(2)
            response = client.get(
                API,
                params={"symbol": symbol, "interval": "1d", "startYear": year, "endYear": year},
            )
        if response.status_code in {404, 500}:
            logger.warning("%s %s returned %s", symbol, year, response.status_code)
            continue
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            continue
        for item in payload:
            opened = datetime.fromtimestamp(int(item["t"]) / 1000, tz=UTC)
            rows[opened] = (
                opened,
                float(item["o"]),
                float(item["h"]),
                float(item["l"]),
                float(item["c"]),
                float(item["v"]),
            )
    return list(rows.values())


def _write(symbol: str, rows: list[tuple[object, ...]]) -> int:
    payload = [
        (symbol, opened, open_, high, low, close, volume)
        for opened, open_, high, low, close, volume in rows
    ]
    with connect(settings.database_url) as conn:
        conn.execute(INSERT_SYMBOL, (symbol, symbol))
        if payload:
            with conn.cursor() as cursor:
                cursor.executemany(INSERT_BARS, payload)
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
