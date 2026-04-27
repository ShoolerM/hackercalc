"""Main application for HackerCalc."""

import re
import shutil
import subprocess
import sys
from dataclasses import dataclass

from rich.align import Align
from rich.text import Text
from textual.app import App, ComposeResult, ScreenStackError
from textual.binding import Binding
from textual.containers import Vertical
from textual.events import Key
from textual.widgets import RichLog

from engine.calculator import CalculatorEngine
from engine.formatter import ValueFormatter
from engine.types import ChunkSize, DisplayConfig, Endianness, Signedness
from ui.components.command import ExCommandInput
from ui.components.display import ResultDisplay
from ui.components.history import HistoryLog
from ui.components.info_pane import InfoPane
from ui.components.input import ExpressionInput
from ui.components.status import StatusBar

MODES = {"normal", "command", "ex"}

CHUNK_KEYS = {
    "n": ChunkSize.NIBBLE,
    "b": ChunkSize.BYTE,
    "w": ChunkSize.WORD,
    "d": ChunkSize.DWORD,
    "q": ChunkSize.QWORD,
}

QUICK_TOGGLE_KEYS = {
    # Key, row_name, target_visible
    "D": ("integer", True),
    "B": ("binary", True),
    "H": ("hex", True),
    "A": ("ascii", True),
    "I": ("integer", False),
    "F": ("float", False),
}

COMMAND_MODE_KEYS = frozenset(
    {
        "n",
        "b",
        "w",
        "d",
        "q",
        "e",
        "s",
        "c",
        ":",
        "i",
        "D",
        "B",
        "H",
        "A",
        "I",
        "F",
        "y",
    }
)

KEYBINDS_HELP = (
    "HackerCalc Keybinds\n"
    "\n"
    "Mode Navigation\n"
    "  i                 command -> normal\n"
    "  :                 command -> ex\n"
    "  Escape            normal/ex -> command\n"
    "\n"
    "Command Mode\n"
    "  n b w d q         set chunk size (nibble/byte/word/dword/qword)\n"
    "  e / s             toggle endian / signedness\n"
    "  c                 clear state, history, and display\n"
    "  Up / Down         move active row\n"
    "  Left / Right      move row cursor\n"
    "  Shift+Left/Right  select text on active row\n"
    "  y                 copy selection (or whole active row)\n"
    "\n"
    "History Output Row (highlighted)\n"
    "  H I F B A         reformat selected history output row\n"
    "\n"
    "No History Output Selected\n"
    "  B / H / A         toggle binary / hex / ascii rows\n"
    "  I / F             toggle integer / float rows"
)

HISTORY_OUTPUT_FORMAT_KEYS = {
    "I": "integer",
    "F": "float",
    "B": "binary",
    "H": "hex",
    "A": "ascii",
}

ACTIVE_ROW_HIGHLIGHT_COLOR = "#D8C66A"


@dataclass
class HistoryRow:
    """Renderable history row plus metadata for navigation-time formatting."""

    kind: str
    text: str
    result: object | None = None
    format_name: str | None = None


class CalcApp(App):
    """Main HackerCalc application with vim-style mode switching."""

    CSS = """
    Screen {
        layout: vertical;
        background: $background;
        overflow: hidden hidden;
    }

    #history {
        height: 1fr;
        overflow-y: auto;
        overflow-x: hidden;
    }

    #bottom-stack {
        height: auto;
    }

    #expression {
        margin: 1;
    }

    #result-display {
        margin: 1;
    }

    #status-bar {
        height: 1;
        background: blue;
        color: white;
        padding-left: 1;
    }

    #command {
        height: 3;
        margin: 0 1;
        display: none;
    }
    """

    TITLE = "HackerCalc"

    BINDINGS = [
        Binding("escape", "toggle_mode", "Mode"),
        Binding("colon", "enter_ex_mode", "Ex Mode"),
    ]

    def compose(self) -> ComposeResult:
        """Compose the app layout.

        Laid out in order of appearance from top to bottom:
        - History log (RichLog)
        - Expression input (ExpressionInput)
        - Result display (ResultDisplay)
        - Ex command input (ExCommandInput)
        - Status bar (StatusBar)

        Returns:
            ComposeResult: The composed layout of the app.

        """
        yield HistoryLog()
        yield Vertical(
            ExpressionInput(),
            ResultDisplay(self._display_config),
            ExCommandInput(),
            StatusBar(),
            id="bottom-stack",
        )
        yield InfoPane()

    def __init__(self) -> None:
        """Initialize app with engine and default config."""
        super().__init__()
        self.engine = CalculatorEngine()
        self.formatter = ValueFormatter()
        self._display_config = DisplayConfig()
        self._input_mode: str = "command"
        self._last_result: object = None
        self._input_widget: ExpressionInput | None = None
        self._history_rows: list[HistoryRow] = []
        self._active_row_index: int = 0
        self._selection_anchor: int | None = None
        self._selection_cursor: int = 0
        self._dismiss_copy_banner_on_next_key: bool = False

    def on_mount(self) -> None:
        """Set initial mode and replay existing history when the app starts.

        Args:
            None

        Returns:
            None

        """
        self._input_widget = self.query_one(ExpressionInput)
        self._update_screen()

        history = self.query_one(RichLog)
        history.show_vertical_scrollbar = True
        history.show_horizontal_scrollbar = False
        for entry in self.engine.get_history():
            self._write_history_entry(history, entry.expression, entry.result)

    def on_resize(self) -> None:
        """Refresh the layout after terminal resize updates widget geometry."""
        self.call_after_refresh(self._update_screen)

    def on_key(self, _event: Key) -> None:
        """Dismiss one-shot copy banner on any key event.

        Args:
            _event: Key event.

        """
        self._dismiss_copy_banner_if_needed()

    async def _on_key(self, event: Key) -> None:
        """Handle key events based on current mode.

        In command mode, intercept command keys and prevent them from
        reaching the expression input. In normal and ex modes, let key
        events propagate normally.

        Args:
            event: Key event.

        """
        self._dismiss_copy_banner_if_needed()

        if self._handle_info_pane_dismiss_key(event):
            return

        if self._handle_escape_key(event):
            return

        if self._input_mode == "command":
            self._handle_command_mode_key_event(event)

    def _dismiss_copy_banner_if_needed(self) -> None:
        """Dismiss one-shot copy banner if the next keypress should close it."""
        if self._dismiss_copy_banner_on_next_key and self._is_info_pane_open():
            self.hide_info_pane()
            self._dismiss_copy_banner_on_next_key = False

    def _handle_info_pane_dismiss_key(self, event: Key) -> bool:
        """Handle Escape/Enter dismiss keys when a non-copy info pane is visible.

        Args:
            event: Key event.

        Returns:
            True when the event was handled and should stop propagation.

        """
        if self._is_info_pane_open() and event.key in {"escape", "enter"}:
            self.hide_info_pane()
            event.prevent_default()
            return True
        return False

    def _handle_escape_key(self, event: Key) -> bool:
        """Handle global Escape key behavior.

        Args:
            event: Key event.

        Returns:
            True when the event was handled and should stop propagation.

        """
        if event.key == "escape":
            self.action_toggle_mode()
            event.prevent_default()
            return True
        return False

    def _handle_command_mode_key_event(self, event: Key) -> None:
        """Handle key events while app is in command mode.

        Args:
            event: Key event.

        """
        if event.key in {"up", "down"}:
            self._move_active_row(-1 if event.key == "up" else 1)
            event.prevent_default()
            return

        if event.key in {"left", "right"}:
            self._move_active_row_cursor(-1 if event.key == "left" else 1)
            event.prevent_default()
            return

        if event.key in {"shift+left", "shift+right"}:
            self._adjust_active_row_selection(-1 if event.key == "shift+left" else 1)
            event.prevent_default()
            return

        key = event.character
        if key is None and event.key == "colon":
            key = ":"

        if key is None:
            return

        if self._handle_history_output_format_key(key):
            event.prevent_default()
            return

        if key in COMMAND_MODE_KEYS:
            self.handle_command_key(key)
            event.prevent_default()
        elif key.isprintable():
            event.prevent_default()

    def _handle_history_output_format_key(self, key: str) -> bool:
        """Handle row-specific reformatting for highlighted history output rows.

        Args:
            key: Printable key pressed in command mode.

        Returns:
            True when a highlighted history output row was reformatted.

        """
        format_name = HISTORY_OUTPUT_FORMAT_KEYS.get(key)
        if format_name is None:
            return False

        row = self._get_active_history_output_row()
        if row is None:
            return False

        if row.result is None:
            return False

        row.text = self._format_history_result(row.result, format_name)
        row.format_name = format_name
        self._selection_anchor = None
        self._selection_cursor = 0
        self._apply_navigation_visuals()
        return True

    @property
    def last_result(self) -> object:
        """Return the last evaluation result."""
        return self._last_result

    @last_result.setter
    def last_result(self, value: object) -> None:
        """Set the last evaluation result.

        Args:
            value: Evaluation result.

        """
        self._last_result = value

    @property
    def display_config(self) -> DisplayConfig:
        """Return current display configuration."""
        return self._display_config

    @display_config.setter
    def display_config(self, value: DisplayConfig) -> None:
        """Set the display configuration.

        Args:
            value: New display configuration.

        """
        self._display_config = value

    @property
    def current_mode(self) -> str:
        """Return current input mode."""
        return self._input_mode

    def set_mode(self, mode: str) -> None:
        """Set the current input mode.

        Args:
            mode: One of 'normal', 'command', or 'ex'.

        """
        self._input_mode = mode
        self._update_screen()

    def _update_screen(self) -> None:
        """Update the screen layout based on current mode."""
        try:
            self._refresh_formatted_history_rows()
            status_bar = self.query_one("#status-bar", StatusBar)
            result_display = self.query_one("#result-display", ResultDisplay)
            command_input = self.query_one("#command", ExCommandInput)
            expr_input = self.query_one("#expression", ExpressionInput)

            status_bar.set_mode(self._input_mode)
            status_bar.set_config(self._display_config)
            result_display.sync_state(self._display_config, self._last_result)

            if self._input_mode == "ex":
                self._clear_navigation_visuals()
                command_input.styles.display = "block"
                command_input.focus()
            elif self._input_mode == "normal":
                self._clear_navigation_visuals()
                command_input.styles.display = "none"
                expr_input.focus()
            else:
                command_input.styles.display = "none"
                self.set_focus(None)
                self._apply_navigation_visuals()
        except (AttributeError, IndexError, ScreenStackError):
            pass

    def action_toggle_mode(self) -> None:
        """Handle Escape key mode transitions.

        Escape returns to command mode when in normal or ex modes.
        In command mode, Escape is a no-op.
        """
        self._dismiss_copy_banner_if_needed()
        if self._input_mode in {"normal", "ex"}:
            self.set_mode("command")

    def action_enter_ex_mode(self) -> None:
        """Enter ex mode when ':' is pressed from command mode."""
        self._dismiss_copy_banner_if_needed()
        if self._input_mode == "command":
            self.set_mode("ex")

    def handle_command_key(self, key: str) -> None:
        """Handle a key press in command mode.

        Args:
            key: The key character pressed.

        """
        do_refresh = False

        if key in CHUNK_KEYS:
            self._display_config = self._display_config.with_chunk_size(CHUNK_KEYS[key])
            do_refresh = True
        elif key == "e":
            self._display_config = self._display_config.toggle_endianness()
            do_refresh = True
        elif key == "s":
            self._display_config = self._display_config.toggle_signedness()
            do_refresh = True
        elif key == "c":
            self.engine.clear()
            do_refresh = True
        elif key in QUICK_TOGGLE_KEYS:
            self._handle_quick_toggle(key)
            do_refresh = True
        else:
            do_refresh = self._handle_mode_or_ui_command_key(key)

        if do_refresh:
            self._update_screen()

    def _handle_mode_or_ui_command_key(self, key: str) -> bool:
        """Handle command keys for mode transitions and UI behavior.

        Args:
            key: The key character pressed.

        Returns:
            True when the screen should be refreshed after handling.

        """
        if key == ":":
            self.set_mode("ex")
            return False
        if key == "i":
            self.set_mode("normal")
            return False
        if key == "y":
            self._copy_active_row_to_clipboard()
            return False
        return False

    def _evaluate_input(self, history: RichLog | None = None) -> None:
        """Evaluate the current input expression and add to history.

        Args:
            history: RichLog widget to write expression and result to.

        """
        input_widget = self._input_widget
        if input_widget is None:
            return
        value = input_widget._test_value
        if value:
            if history is None:
                history = self.query_one(RichLog)
            try:
                self._last_result = self.engine.evaluate(value)
                self._write_history_entry(history, value, self._last_result)
            except Exception as e:  # noqa: BLE001
                self._write_history_output(history, value, str(e))
            input_widget._test_value = ""
            self._update_screen()

    def _write_history_entry(self, history: RichLog, expression: str, result: object) -> None:
        """Write an expression and its result to history.

        Args:
            history: RichLog widget that holds evaluation history.
            expression: Source expression entered by the user.
            result: Evaluation result to render on the following line.

        Returns:
            None

        """
        self._write_history_output(history, expression, repr(result), result=result)

    def _write_history_output(
        self,
        history: RichLog,
        expression: str,
        output: str,
        result: object | None = None,
    ) -> None:
        """Write a left-aligned expression and right-aligned output to history.

        Args:
            history: RichLog widget that holds evaluation history.
            expression: Source expression entered by the user.
            output: Output text to render right-aligned beneath the expression.
            result: Underlying evaluated result for history row-specific formatting.

        Returns:
            None

        """
        history.write(expression)
        history.write(Align.right(output), expand=True, shrink=False)
        self._history_rows.append(HistoryRow(kind="expr", text=expression))
        self._history_rows.append(HistoryRow(kind="out", text=output, result=result))

    def _handle_quick_toggle(self, key: str) -> None:
        """Handle a quick toggle key press in normal mode.

        Args:
            key: The toggle key, i.e. (D, B, H, A, I, F).

        """
        row_info: tuple[str, bool] | None = QUICK_TOGGLE_KEYS.get(key)
        if row_info:
            row, _target_visible = row_info
            is_visible: bool = row in self._display_config.visible_rows
            self._display_config = self._display_config.with_row(row, not is_visible)

    def _get_navigation_rows(self) -> list[tuple[str, int, str]]:
        """Build the command-mode row list used by up/down navigation.

        Returns:
            Rows as (kind, row_index, text) triplets for history, input,
            and currently visible output rows.

        """
        rows: list[tuple[str, int, str]] = []
        for idx, row in enumerate(self._history_rows):
            rows.append(("history", idx, row.text))

        try:
            expr_input = self.query_one("#expression", ExpressionInput)
            result_display = self.query_one("#result-display", ResultDisplay)
            rows.append(("input", 0, expr_input.value))
            visible_rows = result_display.get_lines()
            for idx, row_text in enumerate(visible_rows):
                rows.append(("result", idx, row_text))
        except (AttributeError, IndexError, ScreenStackError):
            pass
        return rows

    def _move_active_row(self, delta: int) -> None:
        """Move active row selection within command-mode rows.

        Args:
            delta: Row movement where -1 is up and +1 is down.

        """
        rows = self._get_navigation_rows()
        if not rows:
            return

        self._active_row_index = (self._active_row_index + delta) % len(rows)
        self._selection_anchor = None
        self._selection_cursor = 0
        self._apply_navigation_visuals()

    def _adjust_active_row_selection(self, delta: int) -> None:
        """Adjust text selection bounds on the currently active row.

        Args:
            delta: Selection direction where -1 is left and +1 is right.

        """
        rows = self._get_navigation_rows()
        if not rows:
            return

        row_kind, _row_idx, row_text = rows[self._active_row_index]
        if not row_text:
            return

        min_cursor = self._row_selection_min_cursor(row_kind, row_text)
        self._selection_cursor = max(min_cursor, min(len(row_text), self._selection_cursor))

        if self._selection_anchor is None:
            self._selection_anchor = self._selection_cursor

        text_len = len(row_text)
        self._selection_cursor = max(
            min_cursor,
            min(text_len, self._selection_cursor + delta),
        )
        self._apply_navigation_visuals()

    def _move_active_row_cursor(self, delta: int) -> None:
        """Move active-row cursor without creating or extending a selection.

        Args:
            delta: Cursor direction where -1 is left and +1 is right.

        """
        rows = self._get_navigation_rows()
        if not rows:
            return

        row_kind, _row_idx, row_text = rows[self._active_row_index]
        text_len = len(row_text)
        min_cursor = self._row_selection_min_cursor(row_kind, row_text)
        self._selection_anchor = None
        self._selection_cursor = max(min_cursor, min(text_len, self._selection_cursor + delta))
        self._apply_navigation_visuals()

    def _row_selection_min_cursor(self, row_kind: str, row_text: str) -> int:
        """Return minimum cursor position allowed for active-row selection.

        Args:
            row_kind: Navigation row kind ('history', 'input', or 'result').
            row_text: Visible row text.

        Returns:
            Minimum cursor index for selection/cursor movement.

        """
        if row_kind != "result":
            return 0

        prefix_match = re.match(r"^\([A-Z]\)\s+", row_text)
        if prefix_match is None:
            return 0
        return prefix_match.end()

    def _selection_bounds(self) -> tuple[int, int] | None:
        """Return normalized active-row selection indexes, if any.

        Returns:
            Tuple of (start, end) bounds or None when no text is selected.

        """
        if self._selection_anchor is None:
            return None

        start = min(self._selection_anchor, self._selection_cursor)
        end = max(self._selection_anchor, self._selection_cursor)
        if start == end:
            return None
        return start, end

    def _decorate_row_text(self, row_text: str) -> str:
        """Decorate row text with cursor and optional selection markers.

        Args:
            row_text: Base row text.

        Returns:
            Decorated text with inline cursor and selection bounds.

        """
        cursor = max(0, min(len(row_text), self._selection_cursor))
        selection = self._selection_bounds()
        if selection is None:
            sel_start = -1
            sel_end = -1
        else:
            sel_start, sel_end = selection

        parts: list[str] = []
        for pos in range(len(row_text) + 1):
            if pos == sel_start:
                parts.append("[")
            if pos == cursor:
                parts.append("|")
            if pos < len(row_text):
                parts.append(row_text[pos])
            if pos == sel_end:
                parts.append("]")
        return "".join(parts)

    def _clear_navigation_visuals(self) -> None:
        """Clear active-row highlighting and cursor markers from all widgets."""
        try:
            expr_input = self.query_one("#expression", ExpressionInput)
            expr_input.styles.border = ("none", "transparent")
        except (AttributeError, IndexError, ScreenStackError):
            pass

        try:
            result_display = self.query_one("#result-display", ResultDisplay)
            result_display.styles.border = ("none", "transparent")
            result_display.clear_navigation_focus()
        except (AttributeError, IndexError, ScreenStackError):
            pass

        try:
            history = self.query_one(RichLog)
            history.styles.border = ("none", "transparent")
            self._render_history_rows(history)
        except (AttributeError, IndexError, ScreenStackError):
            pass

    def _render_history_rows(
        self,
        history: RichLog,
        active_row_idx: int | None = None,
    ) -> None:
        """Render history rows preserving expression/output alignment.

        Args:
            history: History widget target.
            active_row_idx: Optional row index to decorate as active.

        """
        history.clear()
        for idx, row in enumerate(self._history_rows):
            renderable: str | Text
            if active_row_idx == idx:
                active_text = self._decorate_row_text(row.text)
                renderable = Text(active_text, style=ACTIVE_ROW_HIGHLIGHT_COLOR)
            else:
                renderable = row.text

            if row.kind == "expr":
                history.write(renderable)
            else:
                history.write(Align.right(renderable), expand=True, shrink=False)

    def _refresh_history_for_current_layout(self) -> None:
        """Rerender history rows using the current viewport width and active selection."""
        try:
            history = self.query_one(RichLog)
        except (AttributeError, IndexError, ScreenStackError):
            return

        active_row_idx: int | None = None
        if self._input_mode == "command":
            rows = self._get_navigation_rows()
            if rows:
                kind, row_idx, _row_text = rows[self._active_row_index]
                if kind == "history":
                    active_row_idx = row_idx

        self._render_history_rows(history, active_row_idx=active_row_idx)

    def _apply_navigation_visuals(self) -> None:
        """Highlight the active row and show cursor position in-place."""
        rows = self._get_navigation_rows()
        if not rows:
            return

        self._clear_navigation_visuals()

        kind, row_idx, row_text = rows[self._active_row_index]
        row_len = len(row_text)
        min_cursor = self._row_selection_min_cursor(kind, row_text)
        if self._selection_anchor is None:
            self._selection_cursor = max(min_cursor, min(row_len, self._selection_cursor))
        else:
            self._selection_anchor = max(min_cursor, min(row_len, self._selection_anchor))
            self._selection_cursor = max(min_cursor, min(row_len, self._selection_cursor))

        if kind == "history":
            self._highlight_history_row(row_idx, row_text)
            return
        if kind == "input":
            self._highlight_input_row()
            return
        if kind == "result":
            self._highlight_result_row(row_idx)

    def _highlight_history_row(self, row_idx: int, row_text: str) -> None:
        """Highlight one history row and render cursor/selection markers.

        Args:
            row_idx: Index of history row to highlight.
            row_text: Raw text of the active history row.

        """
        _ = row_text
        try:
            history = self.query_one(RichLog)
            self._render_history_rows(history, active_row_idx=row_idx)
            self._scroll_history_row_into_view(history, row_idx)
        except (AttributeError, IndexError, ScreenStackError):
            pass

    def _scroll_history_row_into_view(self, history: RichLog, row_idx: int) -> None:
        """Scroll history pane so the active history row stays visible.

        Args:
            history: Mounted history widget.
            row_idx: Active row index in ``self._history_rows``.

        Returns:
            None

        """

        def scroll_to_active_row() -> None:
            viewport_height = history.scrollable_content_region.height
            if viewport_height <= 0:
                return

            top = int(history.scroll_y)
            bottom = top + viewport_height - 1

            if row_idx < top:
                target = row_idx
            elif row_idx > bottom:
                target = row_idx - (viewport_height - 1)
            else:
                return

            history.scroll_to(y=max(0, target), animate=False, force=True)

        history.call_after_refresh(scroll_to_active_row)

    def _get_active_history_output_row(self) -> HistoryRow | None:
        """Return the selected history output row when one is highlighted."""
        rows = self._get_navigation_rows()
        if not rows:
            return None

        kind, row_idx, _row_text = rows[self._active_row_index]
        if kind != "history":
            return None

        row = self._history_rows[row_idx]
        if row.kind != "out":
            return None
        return row

    def _format_history_result(self, result: object, format_name: str) -> str:
        """Format one historical result using current display settings.

        Args:
            result: Historical evaluation result.
            format_name: Target row format name.

        Returns:
            Re-formatted result text for the selected history output row.

        """
        config = DisplayConfig(
            chunk_size=self._display_config.chunk_size,
            endianness=self._display_config.endianness,
            signedness=self._display_config.signedness,
            visible_rows=frozenset({format_name}),
        )
        return self.formatter.format(result, config).get(format_name, repr(result))

    def _refresh_formatted_history_rows(self) -> None:
        """Recompute any history output rows that were reformatted in-place."""
        for row in self._history_rows:
            if row.kind != "out":
                continue
            if row.result is None or row.format_name is None:
                continue
            row.text = self._format_history_result(row.result, row.format_name)

    def _highlight_input_row(self) -> None:
        """Highlight the expression input row and place the cursor marker."""
        try:
            expr_input = self.query_one("#expression", ExpressionInput)
            expr_input.styles.border = ("round", ACTIVE_ROW_HIGHLIGHT_COLOR)
            if hasattr(expr_input, "cursor_position"):
                expr_input.cursor_position = min(len(expr_input.value), self._selection_cursor)
        except (AttributeError, IndexError, ScreenStackError):
            pass

    def _highlight_result_row(self, row_idx: int) -> None:
        """Highlight one visible result row and render selection markers.

        Args:
            row_idx: Index among currently visible output rows.

        """
        try:
            result_display = self.query_one("#result-display", ResultDisplay)
            result_display.styles.border = ("round", ACTIVE_ROW_HIGHLIGHT_COLOR)
            result_display.set_navigation_focus(
                visible_index=row_idx,
                cursor=self._selection_cursor,
                selection=self._selection_bounds(),
            )
        except (AttributeError, IndexError, ScreenStackError):
            pass

    def _copy_active_row_to_clipboard(self) -> None:
        """Copy selected text, or the whole active row, to the clipboard."""
        rows = self._get_navigation_rows()
        if not rows:
            return

        row_kind, _row_idx, row_text = rows[self._active_row_index]
        selection = self._selection_bounds()
        if selection is None:
            to_copy = row_text
        else:
            start, end = selection
            to_copy = row_text[start:end]

        if row_kind == "result":
            to_copy = self._strip_output_row_header(to_copy)

        if not to_copy:
            return

        copied = self._copy_to_system_clipboard(to_copy)
        if copied:
            self.show_info_pane(f"Copied to clipboard:\n{to_copy}", focus=False)
            self._dismiss_copy_banner_on_next_key = True
            return

        self._dismiss_copy_banner_on_next_key = False
        self.show_info_pane("Clipboard copy failed. Install wl-copy, xclip, or xsel, then retry.")

    def _strip_output_row_header(self, text: str) -> str:
        """Remove display row header prefixes from copied output text.

        Args:
            text: Source row text that may include a display prefix.

        Returns:
            Text without a leading row marker such as `(I) `.

        """
        return re.sub(r"^\([A-Z]\)\s+", "", text)

    def _copy_to_system_clipboard(self, text: str) -> bool:
        """Copy text to system clipboard using available platform strategies.

        Args:
            text: Text to copy.

        Returns:
            True if any clipboard strategy succeeded.

        """
        copied = self._try_textual_clipboard(text)
        if self._try_platform_clipboard_command(text):
            return True
        return copied

    def _try_textual_clipboard(self, text: str) -> bool:
        """Attempt clipboard copy through Textual API.

        Args:
            text: Text to copy.

        Returns:
            True if the API call did not raise an exception.

        """
        try:
            self.copy_to_clipboard(text)
        except Exception:  # noqa: BLE001
            return False
        return True

    def _try_platform_clipboard_command(self, text: str) -> bool:
        """Attempt clipboard copy through OS-specific clipboard tools.

        Args:
            text: Text to copy.

        Returns:
            True if any external command succeeds.

        """
        commands: list[list[str]] = []

        if sys.platform.startswith("linux"):
            commands = [
                ["wl-copy"],
                ["xclip", "-selection", "clipboard"],
                ["xsel", "--clipboard", "--input"],
            ]
        elif sys.platform == "darwin":
            commands = [["pbcopy"]]

        for command in commands:
            executable = command[0]
            if shutil.which(executable) is None:
                continue
            try:
                subprocess.run(  # noqa: S603
                    command,
                    check=True,
                    input=text,
                    text=True,
                    timeout=1,
                )
            except (OSError, subprocess.SubprocessError):
                continue
            else:
                return True
        return False

    def _is_info_pane_open(self) -> bool:
        """Return whether the info pane is currently visible."""
        try:
            info_pane = self.query_one("#info-pane", InfoPane)
        except (AttributeError, IndexError, ScreenStackError):
            return False
        return info_pane.styles.display != "none"

    def show_info_pane(self, message: str, *, focus: bool = True) -> None:
        """Show informational output in the overlay pane.

        Args:
            message: Text to show in the info pane.
            focus: Whether the pane should capture keyboard focus.

        """
        info_pane = self.query_one("#info-pane", InfoPane)
        info_pane.show_message(message, focus=focus)

    def hide_info_pane(self) -> None:
        """Hide the informational overlay pane and restore focus."""
        info_pane = self.query_one("#info-pane", InfoPane)
        info_pane.hide_message()

        if self._input_mode == "ex":
            command_input = self.query_one("#command", ExCommandInput)
            command_input.focus()
        elif self._input_mode == "normal":
            expr_input = self.query_one("#expression", ExpressionInput)
            expr_input.focus()
        else:
            self.set_focus(None)

    def present_ex_command_result(self, result: object) -> None:
        """Present ex command output in the shared informational pane.

        Args:
            result: Command return value to render.

        """
        if result is None:
            return

        self._dismiss_copy_banner_on_next_key = False
        message = result if isinstance(result, str) else repr(result)
        self.show_info_pane(message)

    def _execute_command(self, command: str) -> object:
        """Execute an ex command.

        Args:
            command: Ex command string (e.g., ':clear', ':set endian=big').

        Returns:
            Command result or error message.

        """
        cmd = command.strip()
        if not cmd:
            return None

        normalized = cmd if cmd.startswith(":") else f":{cmd}"

        if normalized.startswith(":set "):
            return self._cmd_set(normalized[5:].strip())

        if normalized == ":q":
            self.exit()
            return "Quitting HackerCalc"

        result: object
        if normalized == ":clear":
            self._cmd_clear()
            result = None
        elif normalized == ":mode":
            result = self._input_mode
        elif normalized == ":display":
            result = self._display_config
        elif normalized in {":help", ":keybinds"}:
            result = self._cmd_keybinds()
        else:
            result = f"Unknown command: {normalized}"
        return result

    def _cmd_clear(self) -> None:
        """Handle :clear command.

        Resets calculator state to defaults by clearing history, last result,
        and returning display configuration back to base settings.
        """
        self.engine.clear()
        self._display_config = DisplayConfig()
        self._last_result = None
        self._history_rows.clear()
        self._active_row_index = 0
        self._selection_anchor = None
        self._selection_cursor = 0
        try:
            history = self.query_one(RichLog)
            history.clear()
        except (AttributeError, IndexError, ScreenStackError):
            pass
        self._update_screen()

    def _cmd_keybinds(self) -> str:
        """Return a quick reference for command mode keys."""
        return KEYBINDS_HELP

    def _cmd_set(self, args: str) -> None:
        """Handle :set command.

        Args:
            args: Set arguments.

        """
        if args.startswith("endian="):
            value = args[7:].lower()
            if value == "big":
                self._display_config = self._display_config.with_endianness(Endianness.BIG)
            elif value == "little":
                self._display_config = self._display_config.with_endianness(Endianness.LITTLE)
        elif args == "signed":
            self._display_config = self._display_config.with_signedness(Signedness.SIGNED)
        elif args == "unsigned":
            self._display_config = self._display_config.with_signedness(Signedness.UNSIGNED)
