"""Integration tests for full calculation flow."""

from typing import cast

from rich.align import Align
from textual.widgets import RichLog

from engine.types import ChunkSize, DisplayConfig, Endianness, Signedness
from ui.app import CalcApp
from ui.components.input import ExpressionInput


def test_full_calculation_flow():
    """Verify full calculation flow: input expression, see result in all formats."""
    app = CalcApp()
    app.set_mode("command")

    # Evaluate a hex value
    app._last_result = app.engine.evaluate("0x1234")
    assert app.last_result == 0x1234

    # Verify formatting works for all default visible rows
    config = app.display_config
    formatted = app.formatter.format(app.last_result, config)

    assert "integer" in formatted
    assert formatted["integer"] == "4660"

    assert "binary" in formatted
    assert formatted["binary"] == "0001001000110100"

    assert "hex" in formatted
    assert formatted["hex"] == "1234"


def test_mode_transitions_normal_command_ex_command_normal():
    """Verify mode transition cycle: normal -> command -> ex -> command -> normal."""
    app = CalcApp()

    # Start in command mode
    assert app.current_mode == "command"

    # Transition to normal
    app.set_mode("normal")
    assert app.current_mode == "normal"

    # Transition to command
    app.set_mode("command")
    assert app.current_mode == "command"

    # Transition to ex
    app.handle_command_key(":")
    assert app.current_mode == "ex"

    # Transition back to command
    app.set_mode("command")
    assert app.current_mode == "command"

    # Transition to normal
    app.set_mode("normal")
    assert app.current_mode == "normal"


def test_chunk_size_changes_in_command_mode_affect_display():
    """Verify chunk size changes in command mode affect display output."""
    app = CalcApp()
    app.set_mode("command")

    # Evaluate a 32-bit value
    app._last_result = app.engine.evaluate("0x12345678")

    # Word chunk size (default)
    app.handle_command_key("w")
    assert app.display_config.chunk_size == ChunkSize.WORD

    formatted = app.formatter.format(app.last_result, app.display_config)
    # With WORD chunk size and BIG endianness, hex should show 16-bit chunks
    assert formatted["hex"] == "1234 5678"

    # Byte chunk size
    app.handle_command_key("b")
    assert app.display_config.chunk_size == ChunkSize.BYTE

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "12 34 56 78"

    # Nibble chunk size
    app.handle_command_key("n")
    assert app.display_config.chunk_size == ChunkSize.NIBBLE

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "1 2 3 4 5 6 7 8"


def test_endianness_toggle_affects_display():
    """Verify endianness toggle in command mode affects display output."""
    app = CalcApp()
    app.set_mode("command")

    # Evaluate a 16-bit value
    app._last_result = app.engine.evaluate("0x1234")

    # Big endian (default)
    assert app.display_config.endianness == Endianness.BIG

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["binary"] == "0001001000110100"
    assert formatted["hex"] == "1234"

    # Toggle to little endian
    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.LITTLE

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["binary"] == "0011010000010010"
    assert formatted["hex"] == "3412"


def test_row_visibility_persists_across_calculations():
    """Verify row visibility settings persist after new calculations."""
    app = CalcApp()
    app.set_mode("command")

    # Start with default visible rows: integer, binary, hex
    initial_rows = app.display_config.visible_rows
    assert initial_rows == frozenset({"integer", "binary", "hex"})

    # First calculation
    app._last_result = app.engine.evaluate("42")
    formatted_1 = app.formatter.format(app.last_result, app.display_config)
    assert set(formatted_1.keys()) == {"integer", "binary", "hex"}

    # Toggle float row on
    app._display_config = app.display_config.with_row("float", True)
    assert "float" in app.display_config.visible_rows

    # Second calculation
    app._last_result = app.engine.evaluate("3.14")
    formatted_2 = app.formatter.format(app.last_result, app.display_config)
    assert set(formatted_2.keys()) == {"integer", "float", "binary", "hex"}

    # Third calculation
    app._last_result = app.engine.evaluate("100")
    formatted_3 = app.formatter.format(app.last_result, app.display_config)
    assert set(formatted_3.keys()) == {"integer", "float", "binary", "hex"}

    # Toggle float row off
    app._display_config = app.display_config.with_row("float", False)
    assert "float" not in app.display_config.visible_rows

    # Fourth calculation
    app._last_result = app.engine.evaluate("200")
    formatted_4 = app.formatter.format(app.last_result, app.display_config)
    assert set(formatted_4.keys()) == {"integer", "binary", "hex"}


def test_ex_command_clear_works_through_full_flow():
    """Verify :clear ex command resets engine state."""
    app = CalcApp()
    app.set_mode("command")

    # Set some state
    app.engine.evaluate("x = 100")
    assert len(app.engine.get_history()) == 1

    # Switch to ex mode
    app.handle_command_key(":")
    assert app.current_mode == "ex"

    # Execute clear command
    result = app._execute_command(":clear")
    assert result is None

    # Verify history is cleared
    assert len(app.engine.get_history()) == 0


def test_ex_command_set_endian_works_through_full_flow():
    """Verify :set endian=big ex command updates display config."""
    app = CalcApp()
    app.set_mode("command")

    # Switch to little endian first
    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.LITTLE

    # Switch to ex mode
    app.handle_command_key(":")
    assert app.current_mode == "ex"

    # Execute set endian=big
    result = app._execute_command(":set endian=big")
    assert result is None

    # Verify endianness is big
    assert app.display_config.endianness == Endianness.BIG


def test_ex_command_set_signed_works_through_full_flow():
    """Verify :set signed ex command updates display config."""
    app = CalcApp()
    app.set_mode("command")

    # Start unsigned
    assert app.display_config.signedness == Signedness.UNSIGNED

    # Switch to ex mode
    app.handle_command_key(":")

    # Execute set signed
    result = app._execute_command(":set signed")
    assert result is None

    # Verify signedness is signed
    assert app.display_config.signedness == Signedness.SIGNED


def test_ex_command_mode_returns_current_mode():
    """Verify :mode ex command returns current mode."""
    app = CalcApp()
    app.set_mode("normal")

    # Switch to ex mode
    app.set_mode("ex")

    # Execute mode command
    result = app._execute_command(":mode")
    assert result == "ex"


def test_ex_command_history_returns_unknown_command():
    """Verify :history ex command is rejected as unknown."""
    app = CalcApp()
    app.set_mode("command")

    # Add some expressions
    app.engine.evaluate("1 + 1")
    app.engine.evaluate("2 + 2")

    # Switch to ex mode
    app.handle_command_key(":")

    # Execute history command
    result = app._execute_command(":history")
    assert isinstance(result, str)
    assert "unknown command" in result.lower()


def test_ex_command_display_returns_config():
    """Verify :display ex command returns display config."""
    app = CalcApp()
    app.set_mode("command")

    # Modify config
    app.handle_command_key("b")
    assert app.display_config.chunk_size == ChunkSize.BYTE

    # Switch to ex mode
    app.handle_command_key(":")

    # Execute display command
    result = cast("DisplayConfig", app._execute_command(":display"))
    assert result.chunk_size == ChunkSize.BYTE
    assert result.endianness == Endianness.BIG


def test_quick_toggle_keys_in_normal_mode():
    """Verify quick toggle keys in normal mode change row visibility."""
    app = CalcApp()
    app.set_mode("normal")

    # Start with default: integer, binary, hex
    assert app.display_config.visible_rows == frozenset({"integer", "binary", "hex"})

    # Toggle ascii on (A)
    app._handle_quick_toggle("A")
    assert "ascii" in app.display_config.visible_rows

    # Toggle float on (F in QUICK_TOGGLE_KEYS is for hiding float)
    # Actually F hides float, let's use a key that shows something
    # D shows integer (already visible)
    # Let's hide integer
    app._handle_quick_toggle("I")
    assert "integer" not in app.display_config.visible_rows

    # Show integer again
    app._handle_quick_toggle("D")
    assert "integer" in app.display_config.visible_rows


def test_variable_persistence_across_calculations():
    """Verify variables persist in engine namespace across calculations."""
    app = CalcApp()
    app.set_mode("command")

    # Set variable
    app.engine.evaluate("x = 10")

    # Use variable in next calculation
    result = app.engine.evaluate("x * 2")
    assert result == 20

    # Verify variable is still accessible
    result2 = app.engine.evaluate("x + x")
    assert result2 == 20


def test_signedness_toggle_affects_negative_display():
    """Verify signedness toggle affects display of negative values."""
    app = CalcApp()
    app.set_mode("command")

    # Evaluate negative value
    app._last_result = app.engine.evaluate("-1")

    # Unsigned (default)
    assert app.display_config.signedness == Signedness.UNSIGNED

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["integer"] == "-1"

    # Toggle to signed
    app.handle_command_key("s")
    assert app.display_config.signedness == Signedness.SIGNED

    formatted = app.formatter.format(app.last_result, app.display_config)
    # Binary of -1 in signed mode (8-bit)
    assert formatted["binary"] == "11111111"


def test_signed_little_endian_integer_matches_binary_sign_bit() -> None:
    """Signed little-endian integer should match the displayed binary sign bit."""
    app = CalcApp()
    app.set_mode("command")

    app._last_result = app.engine.evaluate("0x01FC")

    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.LITTLE

    app.handle_command_key("s")
    assert app.display_config.signedness == Signedness.SIGNED

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["binary"] == "1111110000000001"
    assert formatted["integer"] == "-1023"


def test_signedness_toggle_updates_integer_row_for_high_bit_values() -> None:
    """Signedness toggle should update integer row interpretation for high-bit values."""
    app = CalcApp()
    app.set_mode("command")

    app.handle_command_key("b")
    assert app.display_config.chunk_size == ChunkSize.BYTE

    app._last_result = app.engine.evaluate("0xFF")

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["integer"] == "255"

    app.handle_command_key("s")
    assert app.display_config.signedness == Signedness.SIGNED

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["integer"] == "-1"


def test_unknown_ex_command_returns_error():
    """Verify unknown ex commands return error message."""
    app = CalcApp()
    app.set_mode("ex")

    result = app._execute_command(":unknown_command")
    assert isinstance(result, str)
    assert "Unknown command" in result


def test_full_workflow_with_config_changes():
    """Verify complete workflow with multiple config changes."""
    app = CalcApp()
    app.set_mode("command")

    # 1. Evaluate value
    app._last_result = app.engine.evaluate("0xDEADBEEF")
    assert app.last_result == 0xDEADBEEF

    # 2. Change chunk size to byte
    app.handle_command_key("b")
    assert app.display_config.chunk_size == ChunkSize.BYTE

    # 3. Toggle endianness to little
    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.LITTLE

    # 4. Format with new config
    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "EF BE AD DE"

    # 5. Toggle back to big endian
    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.BIG

    # 6. Verify big endian format
    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "DE AD BE EF"

    # 7. Change chunk size to word
    app.handle_command_key("w")
    assert app.display_config.chunk_size == ChunkSize.WORD

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "DEAD BEEF"

    # 8. Add ascii row
    app._display_config = app.display_config.with_row("ascii", True)
    assert "ascii" in app.display_config.visible_rows

    formatted = app.formatter.format(app.last_result, app.display_config)
    assert "ascii" in formatted

    # 9. Clear engine
    app.handle_command_key("c")
    assert len(app.engine.get_history()) == 0

    # 10. New calculation
    app._last_result = app.engine.evaluate("0x41424344")
    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["ascii"] == "ABCD"


def test_dw_qw_chunk_size_integration():
    """Verify DWORD and QWORD chunk sizes work correctly."""
    app = CalcApp()
    app.set_mode("command")

    # Evaluate 64-bit value
    app._last_result = app.engine.evaluate("0x0102030405060708")

    # DWORD chunk size
    app.handle_command_key("d")
    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "01020304 05060708"

    # QWORD chunk size
    app.handle_command_key("q")
    formatted = app.formatter.format(app.last_result, app.display_config)
    assert formatted["hex"] == "0102030405060708"


def test_ex_set_unsigned_resets_signedness():
    """Verify :set unsigned ex command resets signedness to unsigned."""
    app = CalcApp()
    app.set_mode("command")

    # Toggle to signed
    app.handle_command_key("s")
    assert app.display_config.signedness == Signedness.SIGNED

    # Switch to ex mode
    app.handle_command_key(":")

    # Execute set unsigned
    result = app._execute_command(":set unsigned")
    assert result is None

    # Verify signedness is unsigned
    assert app.display_config.signedness == Signedness.UNSIGNED


def test_multiple_calculations_preserve_config():
    """Verify display config persists across multiple calculations."""
    app = CalcApp()
    app.set_mode("command")

    # Set up custom config
    app.handle_command_key("b")  # byte chunk
    app.handle_command_key("e")  # little endian
    app.handle_command_key("s")  # signed

    app._display_config = app.display_config.with_row("ascii", True)

    expected_config = DisplayConfig(
        chunk_size=ChunkSize.BYTE,
        endianness=Endianness.LITTLE,
        signedness=Signedness.SIGNED,
        visible_rows=frozenset({"integer", "binary", "hex", "ascii"}),
    )

    # First calculation
    app._last_result = app.engine.evaluate("0x4142")
    assert app.display_config == expected_config

    # Second calculation
    app._last_result = app.engine.evaluate("0x4344")
    assert app.display_config == expected_config

    # Third calculation
    app._last_result = app.engine.evaluate("0x4546")
    assert app.display_config == expected_config


def test_history_shows_evaluation_flow():
    """Verify history shows expressions and results in evaluation flow.

    Args:
        None

    Returns:
        None

    Raises:
        AssertionError: If history entries are incorrect.

    """
    app = CalcApp()
    app.set_mode("normal")

    history = RichLog(id="history")

    # Evaluate an expression
    app._input_widget = ExpressionInput()
    app._input_widget._test_value = "42"
    app._evaluate_input(history=history)

    deferred = list(history._deferred_renders)
    # Should have expression and result
    assert len(deferred) >= 2
    assert deferred[0].content == "42"
    assert isinstance(deferred[1].content, Align)
    assert str(deferred[1].content.renderable) == "42"
    assert deferred[1].expand is True
    assert deferred[1].shrink is False
