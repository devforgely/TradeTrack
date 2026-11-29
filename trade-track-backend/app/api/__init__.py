from fastapi import APIRouter

from app.api.routes import backtests, health, market, strategy

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(strategy.router)
api_router.include_router(market.router)
api_router.include_router(backtests.router)
