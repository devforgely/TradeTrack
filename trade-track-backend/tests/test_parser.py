import pytest

from app.domain.strategy.errors import ScriptError
from app.domain.strategy.parser import parse_script
from app.domain.strategy.printer import print_strategy

GOLDEN = """\
# Golden Cross Strategy
IF SMA(50) > SMA(200) AND RSI(14) < 70 THEN BUY
IF SMA(50) < SMA(200) OR RSI(14) > 80 THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%
"""

CANONICAL = """\
IF SMA(50) > SMA(200) AND RSI(14) < 70 THEN BUY
IF SMA(50) < SMA(200) OR RSI(14) > 80 THEN SELL
STOPLOSS 5%
TAKEPROFIT 15%"""


def test_golden_cross_round_trip() -> None:
    printed = print_strategy(parse_script(GOLDEN))
    assert printed == CANONICAL
    assert print_strategy(parse_script(printed)) == CANONICAL


def test_block_form_and_mixed_case() -> None:
    source = """\
if (rsi(14) > 70) {
    short
} else {
    cover
}
"""
    printed = print_strategy(parse_script(source))
    assert (
        printed
        == """\
IF (RSI(14) > 70) {
    SHORT
} ELSE {
    COVER
}"""
    )
    assert print_strategy(parse_script(printed)) == printed


def test_or_inside_and_keeps_parentheses() -> None:
    source = "IF (SMA(1) > 1 OR SMA(2) > 2) AND CLOSE(0) > 0 THEN BUY"
    assert print_strategy(parse_script(source)) == source


def test_unknown_function_reports_line() -> None:
    with pytest.raises(ScriptError) as caught:
        parse_script("IF FOO(1) > 1 THEN BUY")
    assert caught.value.line == 1
    assert "FOO" in caught.value.message


def test_second_stoploss_reports_its_line() -> None:
    with pytest.raises(ScriptError) as caught:
        parse_script("STOPLOSS 5%\nSTOPLOSS 6%\n")
    assert caught.value.line == 2
    assert "STOPLOSS" in caught.value.message
