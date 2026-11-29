import logging
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import api_router
from app.config import settings
from app.infrastructure.db.connection import ensure_schema

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    del app
    try:
        ensure_schema(settings.database_url)
    except psycopg.Error:
        logger.warning("Postgres schema was not applied", exc_info=True)
    yield


app = FastAPI(
    title="TradeTrack API",
    description="Trading journal backend — quant, scraping, and models on Python.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request: object, exc: psycopg.OperationalError) -> JSONResponse:
    del request, exc
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Market database is unavailable. Start Postgres and run the backfill.",
        },
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"service": "trade-track-backend", "docs": "/docs"}
