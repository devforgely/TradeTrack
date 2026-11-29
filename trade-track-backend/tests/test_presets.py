from app.domain.strategy.parser import parse_script
from app.domain.strategy.presets import PRESETS, Preset, category_order, presets_payload


def test_every_preset_parses() -> None:
    for preset in PRESETS:
        parse_script(preset.script)


def test_custom_category_is_appended() -> None:
    extra = Preset(
        id="custom-demo",
        name="Custom Demo",
        description="Fixture",
        category="custom-demo",
        script="IF CLOSE(0) > 0 THEN BUY",
    )
    categories = category_order([*PRESETS, extra])
    assert categories[:5] == [
        "Trend",
        "Mean Reversion",
        "Momentum",
        "Breakout",
        "Multi-Indicator",
    ]
    assert categories[-1] == "custom-demo"
    payload = presets_payload([*PRESETS, extra])
    assert payload["categories"] == categories


def test_defined_categories_cover_the_library() -> None:
    names = {preset.name for preset in PRESETS}
    assert "SMA Crossover" in names
    assert "Adaptive Trend & Reversal" in names
    assert len(PRESETS) == 16
