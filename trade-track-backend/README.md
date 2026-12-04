# TradeTrack Backend (Python)

FastAPI service for TradeTrack. Python is the default stack here for quantitative workflows, market data scraping, and model integration.

Tooling: **[uv](https://docs.astral.sh/uv/)**, **Pydantic**, **Ruff**, **pytest**.

## Layout

| Package | Role |
|---------|------|
| `app/api` | Routes in `routes/`. Request and response models in `schemas/`. |
| `app/application` | Use cases. Ingest joins a source to the market writer when a scraper exists. |
| `app/domain/market` | Listing, contract details per instrument type, candles, reader and writer ports |
| `app/domain/strategy` | Rule language, indicators, and the backtest engine |
| `app/infrastructure/db` | Postgres connection and `schema.sql` |
| `app/infrastructure/marketdata` | Postgres implementation of the market reader |
| `app/infrastructure/sources` | One module per vendor. Returns domain objects. No SQL. |
| `app/modeling` | One package per instrument family. Uses that family's contract details. |
| `app/jobs` | CLI entry points, such as `python -m app.jobs.ingest`. Not imported by the API. |
| `analyst` | Streamlit tools for a quant. Each tool imports use cases from `app`. |

A route asks FastAPI for `get_market_data` in the marketdata package. That function builds the Postgres reader. `api`, `analyst`, and `jobs` call use cases. A use case depends only on domain ports. Postgres implements the reader today. A source returns domain objects and does not write SQL; the first scraper is what calls the writer port. Modeling reads domain types and does not import FastAPI or a scraper. The strategy package stays the rule language; a pricing or signal model does not go there.

Equity, ETF, and mutual fund listings have no contract row. Pair, perpetual, bond, option, future, and CFD each have their own details type, matching the tables in `schema.sql`. The HTTP symbol payload stays flat: `base_asset` and `quote_asset` are filled from a pair or a perpetual.

`sources`, `modeling`, `jobs`, and `analyst/` exist now and stay empty until the first feature that needs them.

`analyst` is a Python package installed with this project, so a tool can import `app`. The API does not import `analyst`. Streamlit stays an optional dependency. When the first tool is added, put `streamlit` in an `analyst` dependency group and run:

```bash
uv run --group analyst streamlit run analyst/<tool>.py
```

The page calls the same use cases as the API. A later tool can sit in `analyst/` beside the Streamlit pages.

## Setup

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.11+ (`requires-python` in `pyproject.toml`).

```bash
cd trade-track-backend
copy .env.template .env   # Windows (use cp on Unix)
uv sync --all-groups
```

## Run

```bash
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 5205
```

- API: http://127.0.0.1:5205  
- OpenAPI UI: http://127.0.0.1:5205/docs  

Configuration lives in `.env` (gitignored). Start from **`.env.template`**, which lists all variables (prefix `TRADETRACK_`):

- `TRADETRACK_HOST`, `TRADETRACK_PORT`, `TRADETRACK_LOG_LEVEL`
- `TRADETRACK_CORS_ORIGINS` — JSON array, e.g. `["http://localhost:5173"]`

## Lint & test

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
