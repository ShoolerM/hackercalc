"""Tests for the expression input component."""

from textual.widgets import RichLog

from ui.app import CalcApp
from ui.components.input import QUICK_TOGGLE_KEYS, ExpressionInput


def test_input_widget_has_correct_id() -> None:
    input_widget = ExpressionInput()
    assert input_widget.id == "expression"


def test_input_widget_has_placeholder() -> None:
    input_widget = ExpressionInput()
    assert input_widget.placeholder == "> "


def test_quick_toggle_keys_defined() -> None:
    assert "D" in QUICK_TOGGLE_KEYS
    assert "B" in QUICK_TOGGLE_KEYS
    assert "H" in QUICK_TOGGLE_KEYS
    assert "A" in QUICK_TOGGLE_KEYS
    assert "I" in QUICK_TOGGLE_KEYS
    assert "F" in QUICK_TOGGLE_KEYS


def test_quick_toggle_d_key_toggles_integer() -> None:
    assert QUICK_TOGGLE_KEYS["D"] == ("integer", True)


def test_quick_toggle_b_key_toggles_binary() -> None:
    assert QUICK_TOGGLE_KEYS["B"] == ("binary", True)


def test_quick_toggle_h_key_toggles_hex() -> None:
    assert QUICK_TOGGLE_KEYS["H"] == ("hex", True)


def test_quick_toggle_a_key_toggles_ascii() -> None:
    assert QUICK_TOGGLE_KEYS["A"] == ("ascii", True)


def test_quick_toggle_i_key_toggles_integer_off() -> None:
    assert QUICK_TOGGLE_KEYS["I"] == ("integer", False)


def test_quick_toggle_f_key_toggles_float_off() -> None:
    assert QUICK_TOGGLE_KEYS["F"] == ("float", False)


def test_app_evaluates_expression_on_enter() -> None:
    app = CalcApp()
    app.set_mode("normal")

    history = RichLog(id="history")
    app._input_widget = ExpressionInput()
    app._last_result = None

    app._input_widget._test_value = "42"
    app._evaluate_input(history)

    assert app.last_result == 42
    engine_history = app.engine.get_history()
    assert len(engine_history) == 1
    assert engine_history[-1].expression == "42"


def test_app_clears_input_after_evaluation() -> None:
    app = CalcApp()
    app.set_mode("normal")

    history = RichLog(id="history")
    app._input_widget = ExpressionInput()
    app._input_widget._test_value = "100"

    app._evaluate_input(history)

    assert app._input_widget._test_value == ""


def test_app_stores_last_result_from_assignment() -> None:
    app = CalcApp()
    app.set_mode("normal")

    history = RichLog(id="history")
    app._input_widget = ExpressionInput()
    app._input_widget._test_value = "x = 5 * 3"

    app._evaluate_input(history)

    assert app.last_result is None
    assert app.engine.evaluate("x") == 15


def test_app_quick_toggle_d_toggles_integer() -> None:
    app = CalcApp()
    app.set_mode("normal")

    assert "integer" in app.display_config.visible_rows
    app._handle_quick_toggle("D")
    assert "integer" not in app.display_config.visible_rows


def test_app_quick_toggle_b_toggles_binary() -> None:
    app = CalcApp()
    app.set_mode("normal")

    assert "binary" in app.display_config.visible_rows
    app._handle_quick_toggle("B")
    assert "binary" not in app.display_config.visible_rows


def test_app_quick_toggle_h_toggles_hex() -> None:
    app = CalcApp()
    app.set_mode("normal")

    assert "hex" in app.display_config.visible_rows
    app._handle_quick_toggle("H")
    assert "hex" not in app.display_config.visible_rows


def test_app_quick_toggle_a_shows_ascii() -> None:
    app = CalcApp()
    app.set_mode("normal")

    assert "ascii" not in app.display_config.visible_rows
    app._handle_quick_toggle("A")
    assert "ascii" in app.display_config.visible_rows


def test_app_quick_toggle_i_hides_integer() -> None:
    app = CalcApp()
    app.set_mode("normal")

    assert "integer" in app.display_config.visible_rows
    app._handle_quick_toggle("I")
    assert "integer" not in app.display_config.visible_rows


def test_app_quick_toggle_f_toggles_float() -> None:
    app = CalcApp()
    app.set_mode("normal")

    assert "float" not in app.display_config.visible_rows
    app._handle_quick_toggle("F")
    assert "float" in app.display_config.visible_rows


def test_app_quick_toggle_show_then_hide() -> None:
    app = CalcApp()
    app.set_mode("normal")

    app._handle_quick_toggle("A")
    assert "ascii" in app.display_config.visible_rows
    app._handle_quick_toggle("I")
    assert "integer" not in app.display_config.visible_rows


def test_expression_input_has_on_submitted() -> None:
    assert hasattr(ExpressionInput, "on_submitted")
