"""Importing this package registers every built-in series."""

from app.domain.strategy.indicators import (  # noqa: F401
    averages,
    bollinger,
    macd,
    oscillators,
    other,
    price,
)
