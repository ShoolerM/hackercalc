"""Tests for the main app shell."""

import asyncio
from collections.abc import Callable
from typing import TYPE_CHECKING, cast

from rich.align import Align
from textual.containers import Vertical
from textual.content import Content
from textual.message_pump import Callback
from textual.widgets import RichLog

from engine.types import ChunkSize, Endianness, Signedness
from ui.app import CalcApp
from ui.components.command import ExCommandInput
from ui.components.display import ResultDisplay
from ui.components.history import HistoryLog
from ui.components.info_pane import InfoPane
from ui.components.input import ExpressionInput

if TYPE_CHECKING:
    from textual.events import Resize


def test_app_has_correct_title() -> None:
    app = CalcApp()
    assert app.title == "HackerCalc"


def test_app_starts_in_command_mode() -> None:
    app = CalcApp()
    assert app.current_mode == "command"


def test_app_has_default_display_config() -> None:
    app = CalcApp()
    config = app.display_config
    assert config.chunk_size == ChunkSize.WORD
    assert config.endianness == Endianness.BIG
    assert config.signedness == Signedness.UNSIGNED
    assert config.visible_rows == frozenset({"integer", "binary", "hex"})


def test_escape_switches_to_command_mode_from_normal() -> None:
    """Verify Escape returns to command mode when app is in normal mode."""
    app = CalcApp()
    app.set_mode("normal")
    assert app.current_mode == "normal"
    app.action_toggle_mode()
    assert app.current_mode == "command"


def test_escape_does_not_switch_to_ex_mode_from_command() -> None:
    """Verify Escape is a no-op while already in command mode."""
    app = CalcApp()
    app.set_mode("command")
    assert app.current_mode == "command"
    app.action_toggle_mode()
    assert app.current_mode == "command"


def test_escape_from_expression_input_switches_to_command_mode() -> None:
    """Verify Escape in focused expression input returns app to command mode."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app.query_one(ExpressionInput).focus()

            await pilot.press("escape")

            assert app.current_mode == "command"

    asyncio.run(run_app_test())


def test_command_mode_i_key_switches_to_normal_mode() -> None:
    """Verify i in command mode switches the app into normal mode."""
    app = CalcApp()
    app.set_mode("command")

    app.handle_command_key("i")

    assert app.current_mode == "normal"


def test_command_mode_uppercase_i_toggles_integer_row() -> None:
    """Verify I in command mode toggles integer row visibility on and off."""
    app = CalcApp()
    app.set_mode("command")

    assert "integer" in app.display_config.visible_rows

    app.handle_command_key("I")
    assert "integer" not in app.display_config.visible_rows

    app.handle_command_key("I")
    assert "integer" in app.display_config.visible_rows


def test_command_mode_row_toggle_keys_update_visibility() -> None:
    """Verify command mode row keys toggle binary, hex, ascii, and integer rows."""
    app = CalcApp()
    app.set_mode("command")

    assert "binary" in app.display_config.visible_rows
    assert "hex" in app.display_config.visible_rows
    assert "ascii" not in app.display_config.visible_rows
    assert "integer" in app.display_config.visible_rows

    app.handle_command_key("B")
    app.handle_command_key("H")
    app.handle_command_key("A")
    app.handle_command_key("I")

    assert "binary" not in app.display_config.visible_rows
    assert "hex" not in app.display_config.visible_rows
    assert "ascii" in app.display_config.visible_rows
    assert "integer" not in app.display_config.visible_rows


def test_ex_mode_i_key_does_not_switch_mode() -> None:
    """Verify i is ignored by command-mode handler when entering ex text."""

    class DummyKeyEvent:
        """Minimal key event stub for invoking app key handling in tests."""

        def __init__(self, character: str) -> None:
            self.character = character
            self.key = character

        def prevent_default(self) -> None:
            """Mimic textual key event API used by CalcApp._on_key."""
            return

    app = CalcApp()
    app.set_mode("ex")

    asyncio.run(app._on_key(DummyKeyEvent("i")))  # ty: ignore[invalid-argument-type]

    assert app.current_mode == "ex"


def test_escape_in_ex_command_entry_returns_to_command_mode() -> None:
    """Verify Escape while typing ex command returns to command mode."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("command")
            app.handle_command_key(":")
            assert app.current_mode == "ex"

            await pilot.press("escape")

            assert app.current_mode == "command"

    asyncio.run(run_app_test())


def test_ex_mode_shows_command_input_and_accepts_typing() -> None:
    """Verify ex input is visible and captures typed characters in ex mode."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("ex")
            command_input = app.query_one("#command", ExCommandInput)
            await pilot.press("h", "e", "l", "p")

            assert command_input.styles.display == "block"
            assert command_input.value == "help"

    asyncio.run(run_app_test())


def test_ex_command_submission_does_not_write_to_history() -> None:
    """Verify ex command execution does not append command/output lines to history."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            history = app.query_one(RichLog)
            app.set_mode("ex")

            await pilot.press("h", "e", "l", "p", "enter")

            deferred = list(history._deferred_renders)
            assert deferred == []
            assert app.current_mode == "command"

    asyncio.run(run_app_test())


def test_help_command_shows_info_pane_overlay() -> None:
    """Verify :help displays informational text in the temporary info pane."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("ex")
            info_pane = app.query_one("#info-pane", InfoPane)

            await pilot.press("h", "e", "l", "p", "enter")

            assert info_pane.styles.display == "block"
            assert "hackercalc keybinds" in info_pane.message.lower()
            assert "mode navigation" in info_pane.message.lower()

    asyncio.run(run_app_test())


def test_history_command_shows_unknown_command_in_info_pane() -> None:
    """Verify :history displays unknown-command text in the info pane."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "125*5"
            app._evaluate_input()

            app.set_mode("ex")
            info_pane = app.query_one("#info-pane", InfoPane)

            await pilot.press("h", "i", "s", "t", "o", "r", "y", "enter")

            assert info_pane.styles.display == "block"
            assert "unknown command" in info_pane.message.lower()
            assert ":history" in info_pane.message

    asyncio.run(run_app_test())


def test_info_pane_default_css_does_not_cap_help_height() -> None:
    """Verify the info pane CSS does not hard-cap help overlay height."""
    assert "max-height" not in InfoPane.DEFAULT_CSS
    assert "height: auto;" in InfoPane.DEFAULT_CSS


def test_info_pane_hides_on_escape() -> None:
    """Verify Escape dismisses the informational overlay when it is open."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("ex")
            info_pane = app.query_one("#info-pane", InfoPane)

            await pilot.press("h", "e", "l", "p", "enter")
            assert info_pane.styles.display == "block"

            await pilot.press("escape")

            assert info_pane.styles.display == "none"

    asyncio.run(run_app_test())


def test_command_mode_up_down_navigates_rows() -> None:
    """Verify up/down move active selection across command-mode row list."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            original_index = app._active_row_index

            await pilot.press("down")
            assert app._active_row_index != original_index

            await pilot.press("up")
            assert app._active_row_index == original_index

    asyncio.run(run_app_test())


def test_shift_right_selects_text_on_active_row() -> None:
    """Verify shift+right builds a selection on the active row."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "1234"
            app._evaluate_input()

            app.set_mode("command")
            await pilot.press("shift+right", "shift+right")

            assert app._selection_bounds() == (0, 2)

    asyncio.run(run_app_test())


def test_left_right_moves_cursor_without_selection_on_active_row() -> None:
    """Verify left/right moves cursor in command mode without creating a selection."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "1234"
            app._evaluate_input()

            app.set_mode("command")
            await pilot.press("right", "right", "left")

            assert app._selection_cursor == 1
            assert app._selection_bounds() is None

    asyncio.run(run_app_test())


def test_result_row_shift_selection_starts_after_row_prefix() -> None:
    """Verify result-row shift selection starts at the numeric value, not `(X)` prefix."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 3

            await pilot.press("shift+right", "shift+right")

            assert app._selection_bounds() == (4, 6)

    asyncio.run(run_app_test())


def test_result_row_cursor_starts_at_value_when_row_becomes_active() -> None:
    """Verify cursor snaps to value start when moving onto a result row."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "1234"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 2

            await pilot.press("down")

            result_display = app.query_one("#result-display", ResultDisplay)
            first_visible = result_display._static_widgets[0]
            rendered = str(first_visible.render())

            assert app._selection_cursor == 4
            assert rendered.startswith("(I) |1234")

    asyncio.run(run_app_test())


def test_left_right_does_not_move_selection_cursor_outside_command_mode() -> None:
    """Verify normal mode ignores command-only left/right row navigation handling."""

    class DummyKeyEvent:
        """Minimal key event stub for invoking app key handling in tests."""

        def __init__(self, key: str) -> None:
            self.key = key
            self.character = None

        def prevent_default(self) -> None:
            """Mimic textual key event API used by CalcApp._on_key."""
            return

    app = CalcApp()
    app.set_mode("normal")
    app._selection_cursor = 2

    asyncio.run(app._on_key(DummyKeyEvent("right")))  # ty: ignore[invalid-argument-type]

    assert app._selection_cursor == 2


def test_command_mode_y_copies_selected_text_to_clipboard() -> None:
    """Verify y in command mode copies selected active-row text."""

    class ClipboardSpyApp(CalcApp):
        """CalcApp variant that records clipboard writes for tests."""

        def __init__(self) -> None:
            super().__init__()
            self.copied_text = ""

        def copy_to_clipboard(self, text: str) -> None:
            self.copied_text = text

    async def run_app_test() -> None:
        app = ClipboardSpyApp()

        async with app.run_test():
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "abcd"
            app._evaluate_input()

            app.set_mode("command")
            app._adjust_active_row_selection(1)
            app._adjust_active_row_selection(1)
            app.handle_command_key("y")

            assert app.copied_text == "ab"

    asyncio.run(run_app_test())


def test_navigation_highlights_result_row_in_place_with_cursor() -> None:
    """Verify active result row uses border highlight and shows cursor marker."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test():
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 3
            app._selection_cursor = 1
            app._apply_navigation_visuals()

            result_display = app.query_one("#result-display", ResultDisplay)
            first_visible = result_display._static_widgets[0]
            rendered = str(first_visible.render())
            assert result_display.styles.border_top[0] == "round"
            assert "│" not in rendered
            assert "|" in rendered

    asyncio.run(run_app_test())


def test_result_row_selected_text_uses_light_blue_highlight_style() -> None:
    """Verify active result-row selections are styled using light-blue highlight text."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 3
            await pilot.press("shift+right", "shift+right")

            result_display = app.query_one("#result-display", ResultDisplay)
            first_visible = result_display._static_widgets[0]
            rendered = first_visible.render()

            assert isinstance(rendered, Content)
            assert any("rgb(125,207,255)" in str(span.style).lower() for span in rendered.spans)

    asyncio.run(run_app_test())


def test_navigation_highlights_history_row_in_place_with_cursor_marker() -> None:
    """Verify active history row is highlighted in place with a cursor marker."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test():
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")

            history = app.query_one(RichLog)

            assert history.styles.border_top[0] != "round"
            assert history.lines
            assert "|" in history.lines[0].text

    asyncio.run(run_app_test())


def test_history_rerender_keeps_output_right_aligned() -> None:
    """Verify history rerender path preserves right alignment for output rows."""
    app = CalcApp()
    history = RichLog(id="history")

    app._write_history_output(history, "1+1", "2")
    app._render_history_rows(history)

    deferred = list(history._deferred_renders)
    assert deferred[0].content == "1+1"
    assert isinstance(deferred[1].content, Align)
    assert str(deferred[1].content.renderable) == "2"


def test_history_active_highlight_does_not_mutate_row_text() -> None:
    """Verify active history highlighting keeps row text unchanged."""
    app = CalcApp()
    history = RichLog(id="history")

    app._write_history_output(history, "254 * 2", "508")
    app._render_history_rows(history, active_row_idx=0)

    assert app._history_rows[0].text == "254 * 2"


def test_history_output_row_can_be_reformatted_with_uppercase_key() -> None:
    """Verify B reformats highlighted history output row instead of changing chunk size."""
    app = CalcApp()
    history = RichLog(id="history")

    app._write_history_entry(history, "42", 42)
    app._active_row_index = 1

    app._handle_history_output_format_key("B")

    assert app.display_config.chunk_size == ChunkSize.WORD
    assert app._history_rows[1].text == "00101010"


def test_history_output_row_reformats_update_with_chunk_and_endianness_changes() -> None:
    """Verify reformatted history output rows refresh on chunk size and endianness changes."""
    app = CalcApp()
    history = RichLog(id="history")

    app._write_history_entry(history, "0x1234", 0x1234)
    app._active_row_index = 1
    app._handle_history_output_format_key("H")

    assert app._history_rows[1].text == "1234"

    app.handle_command_key("b")
    assert app._history_rows[1].text == "12 34"

    app.handle_command_key("e")
    assert app._history_rows[1].text == "34 12"


def test_history_output_row_reformats_update_with_signedness_changes() -> None:
    """Verify reformatted history integer rows refresh on signedness changes."""
    app = CalcApp()
    history = RichLog(id="history")

    app._write_history_entry(history, "0xFF", 0xFF)
    app._active_row_index = 1
    app._handle_history_output_format_key("I")

    assert app._history_rows[1].text == "255"

    app.handle_command_key("s")
    assert app._history_rows[1].text == "-1"


def test_command_mode_b_still_changes_chunk_size_when_history_output_not_selected() -> None:
    """Verify normal b binding still updates chunk size when no history output is active."""
    app = CalcApp()
    app.set_mode("command")

    app.handle_command_key("b")

    assert app.display_config.chunk_size == ChunkSize.BYTE


def test_copy_active_row_shows_failure_message_when_clipboard_unavailable() -> None:
    """Verify clipboard failure path shows actionable info message."""

    class CopyFailApp(CalcApp):
        """CalcApp variant that forces clipboard copy failure."""

        def _copy_to_system_clipboard(self, text: str) -> bool:
            _ = text
            return False

    async def run_app_test() -> None:
        app = CopyFailApp()

        async with app.run_test():
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "abcd"
            app._evaluate_input()

            app.set_mode("command")
            app._adjust_active_row_selection(1)
            app._adjust_active_row_selection(1)
            app.handle_command_key("y")

            info_pane = app.query_one("#info-pane", InfoPane)
            assert "clipboard copy failed" in info_pane.message.lower()

    asyncio.run(run_app_test())


def test_command_mode_copy_result_row_excludes_display_header() -> None:
    """Verify copied output row text omits `(X)` display header prefixes."""

    class ClipboardSpyApp(CalcApp):
        """CalcApp variant that records clipboard text for assertions."""

        def __init__(self) -> None:
            super().__init__()
            self.copied_text = ""

        def _copy_to_system_clipboard(self, text: str) -> bool:
            self.copied_text = text
            return True

    async def run_app_test() -> None:
        app = ClipboardSpyApp()

        async with app.run_test():
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 1
            app.handle_command_key("y")

            assert app.copied_text == "42"

    asyncio.run(run_app_test())


def test_command_mode_copy_result_row_defaults_to_whole_row_without_shift_selection() -> None:
    """Verify copy uses entire active output row when no shift selection exists."""

    class ClipboardSpyApp(CalcApp):
        """CalcApp variant that records clipboard text for assertions."""

        def __init__(self) -> None:
            super().__init__()
            self.copied_text = ""

        def _copy_to_system_clipboard(self, text: str) -> bool:
            self.copied_text = text
            return True

    async def run_app_test() -> None:
        app = ClipboardSpyApp()

        async with app.run_test() as pilot:
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "0x1234"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 1
            await pilot.press("right", "right")
            app.handle_command_key("y")

            assert app._selection_bounds() is None
            assert app.copied_text == "4660"

    asyncio.run(run_app_test())


def test_copy_banner_hides_on_next_keypress_and_key_still_executes() -> None:
    """Verify copy banner auto-hides on next key and does not swallow key action."""

    class ClipboardSpyApp(CalcApp):
        """CalcApp variant that forces clipboard success for copy flow tests."""

        def _copy_to_system_clipboard(self, text: str) -> bool:
            _ = text
            return True

    class DummyKeyEvent:
        """Minimal key event stub for invoking app key handling in tests."""

        def __init__(self, key: str, character: str) -> None:
            self.key = key
            self.character = character

        def prevent_default(self) -> None:
            """Mimic textual key event API used by CalcApp._on_key."""
            return

    async def run_app_test() -> None:
        app = ClipboardSpyApp()

        async with app.run_test():
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            app._active_row_index = 0
            app.handle_command_key("y")

            info_pane = app.query_one("#info-pane", InfoPane)
            assert info_pane.styles.display == "block"

            await app._on_key(DummyKeyEvent("n", "n"))  # ty: ignore[invalid-argument-type]

            assert info_pane.styles.display == "none"
            assert app.display_config.chunk_size == ChunkSize.NIBBLE

    asyncio.run(run_app_test())


def test_mode_flow_command_colon_escape_i() -> None:
    """Verify command-mode flow: : enters ex, Escape returns, i enters normal."""
    app = CalcApp()
    app.set_mode("command")

    app.handle_command_key(":")
    assert app.current_mode == "ex"

    app.action_toggle_mode()
    assert app.current_mode == "command"

    app.handle_command_key("i")
    assert app.current_mode == "normal"


def test_command_mode_n_key_sets_nibble_chunk_size() -> None:
    app = CalcApp()
    app.set_mode("command")
    assert app.display_config.chunk_size == ChunkSize.WORD
    app.handle_command_key("n")
    assert app.display_config.chunk_size == ChunkSize.NIBBLE


def test_command_mode_b_key_sets_byte_chunk_size() -> None:
    app = CalcApp()
    app.set_mode("command")
    app.handle_command_key("b")
    assert app.display_config.chunk_size == ChunkSize.BYTE


def test_command_mode_w_key_sets_word_chunk_size() -> None:
    app = CalcApp()
    app.set_mode("command")
    app.handle_command_key("w")
    assert app.display_config.chunk_size == ChunkSize.WORD


def test_command_mode_d_key_sets_dword_chunk_size() -> None:
    app = CalcApp()
    app.set_mode("command")
    app.handle_command_key("d")
    assert app.display_config.chunk_size == ChunkSize.DWORD


def test_command_mode_q_key_sets_qword_chunk_size() -> None:
    app = CalcApp()
    app.set_mode("command")
    app.handle_command_key("q")
    assert app.display_config.chunk_size == ChunkSize.QWORD


def test_command_mode_e_key_toggles_endianness() -> None:
    app = CalcApp()
    app.set_mode("command")
    assert app.display_config.endianness == Endianness.BIG
    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.LITTLE
    app.handle_command_key("e")
    assert app.display_config.endianness == Endianness.BIG


def test_command_mode_s_key_toggles_signedness() -> None:
    app = CalcApp()
    app.set_mode("command")
    assert app.display_config.signedness == Signedness.UNSIGNED
    app.handle_command_key("s")
    assert app.display_config.signedness == Signedness.SIGNED
    app.handle_command_key("s")
    assert app.display_config.signedness == Signedness.UNSIGNED


def test_command_mode_c_key_clears_engine() -> None:
    app = CalcApp()
    app.set_mode("command")
    app.engine.evaluate("x = 1")
    assert len(app.engine.get_history()) == 1
    app.handle_command_key("c")
    assert len(app.engine.get_history()) == 0


def test_command_mode_colon_switches_to_ex_mode() -> None:
    app = CalcApp()
    app.set_mode("command")
    assert app.current_mode == "command"
    app.handle_command_key(":")
    assert app.current_mode == "ex"


def test_app_has_calculator_engine() -> None:
    app = CalcApp()
    assert hasattr(app, "engine")


def test_app_has_formatter() -> None:
    app = CalcApp()
    assert hasattr(app, "formatter")


def test_app_composes_history_richlog() -> None:
    """Verify RichLog history widget exists in compose with correct ID."""
    app = CalcApp()
    widgets = list(app.compose())
    history_widgets = [w for w in widgets if isinstance(w, RichLog) and w.id == "history"]
    assert len(history_widgets) == 1


def test_app_composes_bottom_stack_at_page_bottom() -> None:
    """Verify the result, input, command, and status widgets share a bottom stack."""
    app = CalcApp()

    widgets = list(app.compose())
    bottom_stack = next(
        widget for widget in widgets if isinstance(widget, Vertical) and widget.id == "bottom-stack"
    )

    stack_children = bottom_stack._pending_children
    assert [child.id for child in stack_children] == [
        "expression",
        "result-display",
        "command",
        "status-bar",
    ]


def test_evaluation_adds_to_history() -> None:
    """Verify history stores a left expression line and right-aligned result line."""
    app = CalcApp()
    app.set_mode("normal")

    history = RichLog(id="history")
    app._input_widget = ExpressionInput()
    app._input_widget._test_value = "42"
    app._evaluate_input(history)

    deferred = list(history._deferred_renders)
    assert len(deferred) >= 2
    assert deferred[0].content == "42"
    assert isinstance(deferred[1].content, Align)
    assert str(deferred[1].content.renderable) == "42"
    assert deferred[1].expand is True
    assert deferred[1].shrink is False


def test_history_replays_on_mount() -> None:
    """Verify history replay keeps expressions left and results right-aligned."""
    app = CalcApp()

    app.engine.evaluate("1 + 1")
    app.engine.evaluate("2 + 2")

    # Compose widgets to enable query_one
    history = next(w for w in app.compose() if isinstance(w, RichLog) and w.id == "history")

    # Simulate on_mount behavior
    app._input_widget = ExpressionInput()
    for entry in app.engine.get_history():
        app._write_history_entry(history, entry.expression, entry.result)

    deferred = list(history._deferred_renders)
    assert len(deferred) == 4  # 2 expressions + 2 results
    assert deferred[0].content == "1 + 1"
    assert isinstance(deferred[1].content, Align)
    assert deferred[1].expand is True
    assert deferred[2].content == "2 + 2"
    assert isinstance(deferred[3].content, Align)
    assert deferred[3].expand is True


def test_result_rows_render_in_mounted_app_after_evaluation() -> None:
    """Verify mounted result rows render visible content after evaluation."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test():
            app.set_mode("normal")
            result_display = app.query_one("#result-display", ResultDisplay)
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"

            app._evaluate_input()

            assert result_display.get_lines()[0] == "(I) 42"
            assert str(result_display._static_widgets[0].render()) == "(I) 42"

    asyncio.run(run_app_test())


def test_history_reflows_to_resized_terminal_width() -> None:
    """Verify resized history output lines are rerendered to the new viewport width."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test(size=(80, 24)) as pilot:
            history = app.query_one(RichLog)
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "0x12345678"

            app._evaluate_input()
            await pilot.pause()
            await pilot.resize_terminal(40, 12)
            await pilot.pause()

            assert history.lines[1].cell_length == history.scrollable_content_region.width

    asyncio.run(run_app_test())


def test_history_pane_is_scrollable_when_content_overflows() -> None:
    """Verify overflowing history enables vertical scrolling in the history pane."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test(size=(80, 12)) as pilot:
            history = app.query_one(RichLog)
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)

            for i in range(30):
                app._input_widget._test_value = f"{i}+{i}"
                app._evaluate_input()

            await pilot.pause()

            assert history.show_vertical_scrollbar is True
            assert history.styles.overflow_y == "auto"
            assert history.max_scroll_y > 0

    asyncio.run(run_app_test())


def test_history_navigation_up_scrolls_pane_to_follow_active_row() -> None:
    """Verify command-mode up navigation scrolls history to keep active row visible."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test(size=(80, 12)) as pilot:
            history = app.query_one(RichLog)
            app.set_mode("normal")
            app._input_widget = app.query_one(ExpressionInput)

            for i in range(30):
                app._input_widget._test_value = f"{i}+{i}"
                app._evaluate_input()

            await pilot.pause()
            assert history.max_scroll_y > 0

            app.set_mode("command")
            app._active_row_index = len(app._history_rows) - 1
            app._apply_navigation_visuals()
            await pilot.pause()

            for _ in range(len(app._history_rows) - 1):
                app._move_active_row(-1)

            await pilot.pause()

            assert app._active_row_index == 0
            assert history.scroll_y == 0

    asyncio.run(run_app_test())


def test_history_resize_defers_rerender_until_after_refresh(monkeypatch) -> None:
    """Verify history resize schedules rerender work after refresh instead of inline."""

    class FakeApp:
        """Minimal app stub used to observe scheduled history refresh callbacks."""

        def __init__(self) -> None:
            self.refresh_calls = 0

        def _refresh_history_for_current_layout(self) -> None:
            self.refresh_calls += 1

    class TestHistoryLog(HistoryLog):
        """HistoryLog variant with injectable app and callback scheduling spy."""

        def __init__(self, app: FakeApp) -> None:
            super().__init__()
            self._test_app = app
            self.scheduled_callback: Callable[[], object] | None = None

        @property
        def app(self) -> FakeApp:
            return self._test_app

        def call_after_refresh(
            self,
            callback: Callback,
            *args: object,
            **kwargs: object,
        ) -> bool:
            self.scheduled_callback = lambda: callback(*args, **kwargs)
            return True

    def noop_richlog_on_resize(_self: RichLog, _event: object) -> None:
        """Stub RichLog resize handling so the test only exercises deferral logic."""

    monkeypatch.setattr(RichLog, "on_resize", noop_richlog_on_resize)
    app = FakeApp()
    history = TestHistoryLog(app)

    history.on_resize(cast("Resize", object()))

    assert app.refresh_calls == 0
    callback = history.scheduled_callback
    assert callback is not None
    assert isinstance(callback, Callable)
    callback()
    assert app.refresh_calls == 1


def test_command_mode_row_toggle_updates_mounted_display_immediately() -> None:
    """Verify command-mode row toggle updates visible rows without mode switching."""

    async def run_app_test() -> None:
        app = CalcApp()

        async with app.run_test():
            app.set_mode("normal")
            result_display = app.query_one("#result-display", ResultDisplay)
            app._input_widget = app.query_one(ExpressionInput)
            app._input_widget._test_value = "42"
            app._evaluate_input()

            app.set_mode("command")
            assert any(line.startswith("(I) ") for line in result_display.get_lines())

            app.handle_command_key("I")

            assert app.current_mode == "command"
            assert all(not line.startswith("(I) ") for line in result_display.get_lines())

    asyncio.run(run_app_test())
