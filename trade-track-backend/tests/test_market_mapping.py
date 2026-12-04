from datetime import date, timedelta

from app.domain.market import (
    BondDetails,
    CfdDetails,
    FutureDetails,
    ListingRef,
    OptionDetails,
    PairDetails,
    PerpetualDetails,
)
from app.infrastructure.marketdata.mapping import instrument_from_row


def _row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "venue": "XNAS",
        "symbol": "NVDA",
        "asset_class": "equity",
        "currency": "USD",
        "name": "NVIDIA",
        "calendar": "us_equity",
        "status": "TRADING",
        "first_bar": date(2020, 1, 2),
        "last_bar": date(2024, 1, 2),
        "figi": None,
        "sector": "Technology",
        "industry": None,
        "listed_on": None,
        "pair_base": None,
        "pair_quote": None,
        "perp_base": None,
        "perp_quote": None,
        "funding_interval": None,
        "coupon": None,
        "maturity": None,
        "frequency": None,
        "day_count": None,
        "option_expiry": None,
        "strike": None,
        "right_side": None,
        "style": None,
        "option_multiplier": None,
        "underlying_venue": None,
        "underlying_symbol": None,
        "root": None,
        "future_expiry": None,
        "future_multiplier": None,
        "tick_size": None,
        "contract_size": None,
        "cfd_underlying_venue": None,
        "cfd_underlying_symbol": None,
    }
    row.update(overrides)
    return row


def test_equity_has_no_contract_details() -> None:
    instrument = instrument_from_row(_row(pair_base="SHOULD", pair_quote="IGNORE"))
    assert instrument.details is None
    assert instrument.display == "NVDA"


def test_spot_pair_uses_the_pair_table() -> None:
    instrument = instrument_from_row(
        _row(
            venue="binance",
            symbol="BTCUSDT",
            asset_class="crypto_spot",
            currency="USDT",
            calendar="crypto_24_7",
            pair_base="BTC",
            pair_quote="USDT",
            perp_base="NO",
            perp_quote="PE",
        )
    )
    assert instrument.details == PairDetails(base_asset="BTC", quote_asset="USDT")
    assert instrument.display == "BTC/USDT"


def test_perpetual_uses_the_perpetual_table() -> None:
    instrument = instrument_from_row(
        _row(
            venue="binance",
            symbol="BTCUSDT",
            asset_class="crypto_perpetual",
            currency="USDT",
            calendar="crypto_24_7",
            pair_base="NO",
            pair_quote="PE",
            perp_base="BTC",
            perp_quote="USDT",
            funding_interval=timedelta(hours=8),
        )
    )
    assert instrument.details == PerpetualDetails(
        base_asset="BTC",
        quote_asset="USDT",
        funding_interval=timedelta(hours=8),
    )
    assert instrument.display == "BTC/USDT"


def test_bond_option_future_and_cfd_map_their_own_tables() -> None:
    bond = instrument_from_row(
        _row(
            symbol="US10Y",
            asset_class="bond",
            coupon=4.25,
            maturity=date(2034, 2, 15),
            frequency=2,
            day_count="30/360",
        )
    )
    assert bond.details == BondDetails(
        coupon=4.25,
        maturity=date(2034, 2, 15),
        frequency=2,
        day_count="30/360",
    )

    option = instrument_from_row(
        _row(
            symbol="NVDA240621C00100000",
            asset_class="option",
            option_expiry=date(2024, 6, 21),
            strike=100,
            right_side="call",
            style="american",
            option_multiplier=100,
            underlying_venue="XNAS",
            underlying_symbol="NVDA",
        )
    )
    assert option.details == OptionDetails(
        underlying=ListingRef(venue="XNAS", symbol="NVDA"),
        expiry=date(2024, 6, 21),
        strike=100,
        right_side="call",
        style="american",
        multiplier=100,
    )

    future = instrument_from_row(
        _row(
            venue="XNYM",
            symbol="CL1",
            asset_class="future_continuous",
            root="CL",
            future_expiry=None,
            future_multiplier=1000,
            tick_size=0.01,
        )
    )
    assert future.details == FutureDetails(
        root="CL",
        expiry=None,
        multiplier=1000,
        tick_size=0.01,
    )
    assert future.display == "CL1"

    cfd = instrument_from_row(
        _row(
            venue="broker",
            symbol="NVDA",
            asset_class="cfd",
            contract_size=1,
            cfd_underlying_venue="XNAS",
            cfd_underlying_symbol="NVDA",
        )
    )
    assert cfd.details == CfdDetails(
        contract_size=1,
        underlying=ListingRef(venue="XNAS", symbol="NVDA"),
    )
