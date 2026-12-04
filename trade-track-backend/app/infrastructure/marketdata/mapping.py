"""Turn a Postgres row into a typed instrument."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from app.domain.market.instrument import (
    BondDetails,
    CfdDetails,
    Details,
    FutureDetails,
    Instrument,
    ListingRef,
    OptionDetails,
    PairDetails,
    PerpetualDetails,
)

_PAIR_CLASSES = frozenset({"forex", "commodity_spot", "crypto_spot"})
_FUTURE_CLASSES = frozenset({"future", "future_continuous"})


def instrument_from_row(row: dict[str, object]) -> Instrument:
    asset_class = str(row["asset_class"])
    return Instrument(
        venue=str(row["venue"]),
        symbol=str(row["symbol"]),
        asset_class=asset_class,
        currency=str(row["currency"]),
        name=_text(row["name"]),
        calendar=str(row["calendar"]),
        status=str(row["status"]),
        first_bar=_as_date(row["first_bar"]),
        last_bar=_as_date(row["last_bar"]),
        figi=_text(row["figi"]),
        sector=_text(row["sector"]),
        industry=_text(row["industry"]),
        listed_on=_as_date(row["listed_on"]),
        details=_details(asset_class, row),
    )


def _details(asset_class: str, row: dict[str, object]) -> Details | None:
    if asset_class in _PAIR_CLASSES:
        base = _text(row["pair_base"])
        quote = _text(row["pair_quote"])
        if base and quote:
            return PairDetails(base_asset=base, quote_asset=quote)
        return None
    if asset_class == "crypto_perpetual":
        base = _text(row["perp_base"])
        quote = _text(row["perp_quote"])
        interval = row["funding_interval"]
        if base and quote and isinstance(interval, timedelta):
            return PerpetualDetails(base_asset=base, quote_asset=quote, funding_interval=interval)
        return None
    if asset_class == "bond":
        maturity = _as_date(row["maturity"])
        if maturity is None:
            return None
        return BondDetails(
            coupon=_float(row["coupon"]),
            maturity=maturity,
            frequency=_int(row["frequency"]),
            day_count=_text(row["day_count"]),
        )
    if asset_class == "option":
        expiry = _as_date(row["option_expiry"])
        strike = _float(row["strike"])
        multiplier = _float(row["option_multiplier"])
        underlying = _ref(row["underlying_venue"], row["underlying_symbol"])
        right_side = _right_side(row["right_side"])
        style = _style(row["style"])
        if (
            expiry is None
            or strike is None
            or multiplier is None
            or underlying is None
            or right_side is None
            or style is None
        ):
            return None
        return OptionDetails(
            underlying=underlying,
            expiry=expiry,
            strike=strike,
            right_side=right_side,
            style=style,
            multiplier=multiplier,
        )
    if asset_class in _FUTURE_CLASSES:
        root = _text(row["root"])
        multiplier = _float(row["future_multiplier"])
        tick_size = _float(row["tick_size"])
        if root is None or multiplier is None or tick_size is None:
            return None
        return FutureDetails(
            root=root,
            expiry=_as_date(row["future_expiry"]),
            multiplier=multiplier,
            tick_size=tick_size,
        )
    if asset_class == "cfd":
        contract_size = _float(row["contract_size"])
        if contract_size is None:
            return None
        return CfdDetails(
            contract_size=contract_size,
            underlying=_ref(row["cfd_underlying_venue"], row["cfd_underlying_symbol"]),
        )
    return None


def _ref(venue: object, symbol: object) -> ListingRef | None:
    venue_text = _text(venue)
    symbol_text = _text(symbol)
    if venue_text is None or symbol_text is None:
        return None
    return ListingRef(venue=venue_text, symbol=symbol_text)


def _text(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _right_side(value: object) -> Literal["call", "put"] | None:
    if value == "call":
        return "call"
    if value == "put":
        return "put"
    return None


def _style(value: object) -> Literal["american", "european"] | None:
    if value == "american":
        return "american"
    if value == "european":
        return "european"
    return None


def _float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float | Decimal):
        return None
    return float(value)


def _int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _as_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return None
