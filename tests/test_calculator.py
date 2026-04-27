"""Tests for CalculatorEngine evaluation and state."""

import pytest

from engine.calculator import CalculatorEngine


def test_evaluate_simple_expression():
    engine = CalculatorEngine()
    result = engine.evaluate("2 + 2")
    assert result == 4


def test_evaluate_with_variables():
    engine = CalculatorEngine()
    engine.evaluate("x = 10")
    result = engine.evaluate("x * 2")
    assert result == 20


def test_evaluate_float_expression():
    engine = CalculatorEngine()
    result: object = engine.evaluate("3.14 * 2")
    assert isinstance(result, float)
    assert abs(result - 6.28) < 0.01


def test_clear_session():
    engine = CalculatorEngine()
    engine.evaluate("y = 42")
    engine.clear()
    with pytest.raises(NameError):
        engine.evaluate("y")


def test_get_history():
    engine = CalculatorEngine()
    engine.evaluate("1 + 1")
    engine.evaluate("2 + 2")
    history = engine.get_history()
    assert len(history) == 2
    assert history[-1].result == 4
