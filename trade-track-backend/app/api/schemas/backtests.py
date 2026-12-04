"""Backtest run request."""

from datetime import date

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    script: str
    symbol: str
    start: date
    end: date
    capital: float = Field(gt=0)
    position_size_pct: float = Field(gt=0, le=100)
