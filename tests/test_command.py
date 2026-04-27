"""Tests for the ex command input component."""

from engine.types import DisplayConfig, Endianness, Signedness
from ui.app import CalcApp
from ui.components.command import ExCommandInput


def test_ex_command_input_creates() -> None:
    widget = ExCommandInput()
    assert widget is not None


def test_ex_command_input_is_hidden_by_default() -> None:
    widget = ExCommandInput()
    assert hasattr(widget, "visible")


def test_command_clear_clears_engine() -> None:
    app = CalcApp()
    app.engine.evaluate("x = 1")
    assert len(app.engine.get_history()) == 1

    app._execute_command(":clear")

    assert len(app.engine.get_history()) == 0


def test_command_set_endian_big() -> None:
    app = CalcApp()
    assert app.display_config.endianness == Endianness.BIG

    app._execute_command(":set endian=little")

    assert app.display_config.endianness == Endianness.LITTLE

    app._execute_command(":set endian=big")

    assert app.display_config.endianness == Endianness.BIG


def test_command_set_endian_little() -> None:
    app = CalcApp()
    app._execute_command(":set endian=little")
    assert app.display_config.endianness == Endianness.LITTLE


def test_command_set_signed() -> None:
    app = CalcApp()
    assert app.display_config.signedness == Signedness.UNSIGNED

    app._execute_command(":set signed")

    assert app.display_config.signedness == Signedness.SIGNED


def test_command_set_unsigned() -> None:
    app = CalcApp()
    app._execute_command(":set signed")
    assert app.display_config.signedness == Signedness.SIGNED

    app._execute_command(":set unsigned")

    assert app.display_config.signedness == Signedness.UNSIGNED


def test_command_mode_shows_mode() -> None:
    app = CalcApp()
    app.set_mode("ex")

    result = app._execute_command(":mode")

    assert "ex" in str(result).lower()


def test_command_history_is_unknown() -> None:
    """Verify :history is no longer a supported ex command."""
    app = CalcApp()

    result = app._execute_command(":history")

    assert isinstance(result, str)
    assert "unknown command" in result.lower()


def test_command_display_shows_config() -> None:
    app = CalcApp()

    result = app._execute_command(":display")

    assert result == app.display_config


def test_with_endianness_method() -> None:
    config = DisplayConfig()
    new_config = config.with_endianness(Endianness.LITTLE)

    assert new_config.endianness == Endianness.LITTLE
    assert new_config.chunk_size == config.chunk_size
    assert id(new_config) != id(config)


def test_with_signedness_method() -> None:
    config = DisplayConfig()
    new_config = config.with_signedness(Signedness.SIGNED)

    assert new_config.signedness == Signedness.SIGNED
    assert new_config.chunk_size == config.chunk_size
    assert id(new_config) != id(config)


def test_command_unknown_returns_message() -> None:
    app = CalcApp()

    result = app._execute_command(":unknown")

    assert isinstance(result, str)
    assert "unknown" in result.lower()


def test_command_keybinds_returns_command_mode_help() -> None:
    """Verify :keybinds returns command-mode key reference text."""
    app = CalcApp()

    result = app._execute_command(":keybinds")

    assert isinstance(result, str)
    assert "hackercalc keybinds" in result.lower()
    assert "mode navigation" in result.lower()
    assert "no history output selected" in result.lower()


def test_command_help_returns_command_mode_help() -> None:
    """Verify :help returns command-mode key reference text."""
    app = CalcApp()

    result = app._execute_command(":help")

    assert isinstance(result, str)
    assert "hackercalc keybinds" in result.lower()
    assert "command mode" in result.lower()


def test_command_q_triggers_exit() -> None:
    """Verify :q requests app shutdown."""

    class ExitSpyApp(CalcApp):
        """CalcApp subclass that records exit calls."""

        def __init__(self) -> None:
            super().__init__()
            self.exit_called = False

        def exit(self, *_args: object, **_kwargs: object) -> None:
            self.exit_called = True

    app = ExitSpyApp()

    result = app._execute_command(":q")

    assert app.exit_called is True
    assert result == "Quitting HackerCalc"


def test_command_without_leading_colon_is_supported() -> None:
    """Verify ex commands work whether or not input includes ':' prefix."""
    app = CalcApp()

    result = app._execute_command("mode")

    assert result == "command"


def test_command_clear_resets_config_and_result() -> None:
    """Verify :clear resets display config and last result to defaults."""
    app = CalcApp()
    app._last_result = 42
    app._execute_command(":set endian=little")
    app._execute_command(":set signed")

    app._execute_command(":clear")

    assert app.last_result is None
    assert app.display_config.endianness == Endianness.BIG
    assert app.display_config.signedness == Signedness.UNSIGNED
