"""Tests for the result display component."""

from engine.types import DisplayConfig
from ui.components.display import DisplayKey, ResultDisplay, RowPrefix


def test_row_prefix_values() -> None:
    assert RowPrefix.INTEGER == "(I) "
    assert RowPrefix.FLOAT == "(F) "
    assert RowPrefix.BINARY == "(B) "
    assert RowPrefix.HEX == "(H) "
    assert RowPrefix.ASCII == "(A) "


def test_display_key_mapping() -> None:
    assert DisplayKey.INTEGER == "I"
    assert DisplayKey.FLOAT == "F"
    assert DisplayKey.BINARY == "B"
    assert DisplayKey.HEX == "H"
    assert DisplayKey.ASCII == "A"


def test_result_display_creates_with_config() -> None:
    config = DisplayConfig()
    widget = ResultDisplay(config)
    assert widget.display_config == config


def test_result_display_shows_integer_row() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 42)

    lines = widget.get_lines()
    assert len(lines) == 1
    assert "(I)" in lines[0]
    assert "42" in lines[0]


def test_result_display_shows_binary_row() -> None:
    config = DisplayConfig(visible_rows=frozenset({"binary"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 255)

    lines = widget.get_lines()
    assert any("(B)" in line for line in lines)


def test_result_display_shows_hex_row() -> None:
    config = DisplayConfig(visible_rows=frozenset({"hex"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 255)

    lines = widget.get_lines()
    assert any("(H)" in line for line in lines)


def test_result_display_hides_float_row() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 42)

    lines = widget.get_lines()
    assert len(lines) == 1
    assert "(F)" not in lines[0]


def test_result_display_hides_ascii_row() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 65)

    lines = widget.get_lines()
    assert len(lines) == 1
    assert "(A)" not in lines[0]


def test_result_display_reactive_to_config() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 42)

    lines = widget.get_lines()
    assert len(lines) == 1
    assert any("(I)" in line for line in lines)
    assert not any("(B)" in line for line in lines)

    widget.sync_state(DisplayConfig(visible_rows=frozenset({"binary"})), 42)
    lines = widget.get_lines()
    assert len(lines) == 1
    assert any("(B)" in line for line in lines)
    assert not any("(I)" in line for line in lines)


def test_result_display_reactive_to_result() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 10)

    lines = widget.get_lines()
    assert any("10" in line for line in lines)

    widget.sync_state(config, 20)
    lines = widget.get_lines()
    assert any("20" in line for line in lines)


def test_result_display_empty_when_no_result() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, None)

    lines = widget.get_lines()
    assert lines == []


def test_result_display_handles_string_result() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer", "hex"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, "hello")

    lines = widget.get_lines()
    assert len(lines) == 2


def test_result_display_stacks_visible_rows_without_gaps() -> None:
    config = DisplayConfig(visible_rows=frozenset({"integer", "hex"}))
    widget = ResultDisplay(config)
    widget.sync_state(config, 255)

    lines = widget.get_lines()
    assert len(lines) == 2
    assert lines[0].startswith("(I)")
    assert lines[1].startswith("(H)")


def test_result_display_formatter_used() -> None:
    config = DisplayConfig()
    widget = ResultDisplay(config)

    assert hasattr(widget, "formatter")
