"""Result display widget for HackerCalc."""

from enum import StrEnum
from typing import TYPE_CHECKING, cast

from rich.text import Text
from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Static

from engine.formatter import ValueFormatter
from engine.types import DisplayConfig

if TYPE_CHECKING:
    from textual.reactive import Reactive


class RowPrefix(StrEnum):
    """Row prefix labels with toggle keys."""

    INTEGER = "(I) "
    FLOAT = "(F) "
    BINARY = "(B) "
    HEX = "(H) "
    ASCII = "(A) "


class DisplayKey(StrEnum):
    """Toggle keys for each display row."""

    INTEGER = "I"
    FLOAT = "F"
    BINARY = "B"
    HEX = "H"
    ASCII = "A"


ROW_CONFIG = [
    ("integer", RowPrefix.INTEGER, DisplayKey.INTEGER),
    ("float", RowPrefix.FLOAT, DisplayKey.FLOAT),
    ("binary", RowPrefix.BINARY, DisplayKey.BINARY),
    ("hex", RowPrefix.HEX, DisplayKey.HEX),
    ("ascii", RowPrefix.ASCII, DisplayKey.ASCII),
]

OUTPUT_SELECTION_STYLE = "black on #7DCFFF"


class ResultDisplay(Widget):
    """Display formatted results with toggleable rows.

    Shows integer, float, binary, hex, and ascii representations
    of the last evaluated result.
    """

    DEFAULT_CSS = """
    ResultDisplay {
        height: auto;
    }

    ResultDisplay > Static {
        height: 1;
    }
    """

    display_config = reactive(DisplayConfig())
    last_result = reactive(None)

    def __init__(self, config: DisplayConfig) -> None:
        """Initialize with display configuration.

        Args:
            config: Display configuration.

        """
        super().__init__(id="result-display")
        self.formatter = ValueFormatter()
        self._static_widgets: list[Static] = []
        self._nav_active_visible_index: int | None = None
        self._nav_cursor: int = 0
        self._nav_selection: tuple[int, int] | None = None
        self.display_config = config

    def get_lines(self) -> list[str]:
        """Get formatted display lines.

        Returns:
            List of formatted strings for each visible row.

        """
        config: DisplayConfig = self.display_config
        result: object = self.last_result
        if result is None:
            return []

        formatted: dict[str, str] = self.formatter.format(result, config)
        lines: list[str] = []
        for row_name, prefix, _key in ROW_CONFIG:
            if row_name in config.visible_rows:
                value = formatted.get(row_name, "")
                lines.append(f"{prefix.value}{value}")
        return lines

    def compose(self) -> ComposeResult:
        """Compose the display rows.

        Creates the child widgets that will be used to display the content.
        Creates a Static widget for each possible row (integer, float, binary, hex, ascii)
        and stores them in self._static_widgets.
        These Static widgets will later be updated with the formatted result
        values and shown or hidden based on the display configuration.

        Returns:
            An iterable of Static widgets for each display row.

        """
        for _row_name, _prefix, _key in ROW_CONFIG:
            widget: Static = Static("")
            self._static_widgets.append(widget)
            yield widget

    def on_mount(self) -> None:
        """Refresh lines after compose completes."""
        self._refresh_lines()

    def watch_display_config(self, _: DisplayConfig) -> None:
        """Update displayed lines when display config changes."""
        if self._static_widgets:
            self._refresh_lines()

    def watch_last_result(self, _: object) -> None:
        """Update displayed lines when last result changes."""
        if self._static_widgets:
            self._refresh_lines()

    def sync_state(self, config: DisplayConfig, result: object) -> None:
        """Synchronize the mounted widget state with app-level display data.

        Args:
            config: Current display configuration.
            result: Current evaluation result.

        Returns:
            None

        """
        self.display_config = config
        self.set_reactive(cast("Reactive[object]", type(self).last_result), result)
        if self._static_widgets:
            self._refresh_lines()

    def _refresh_lines(self) -> None:
        """Refresh all line widgets."""
        config = self.display_config
        result = self.last_result

        if result is None:
            for static_widget in self._static_widgets:
                static_widget.update("")
                static_widget.styles.display = "none"
            return

        formatted = self.formatter.format(result, config)
        visible_index = 0
        for static_widget, (row_name, prefix, _key) in zip(
            self._static_widgets,
            ROW_CONFIG,
            strict=True,
        ):
            if row_name in config.visible_rows:
                value = formatted.get(row_name, "")
                base_text = f"{prefix.value}{value}"
                row_text = self._with_navigation_markers(base_text, visible_index)
                static_widget.update(row_text)
                static_widget.styles.display = "block"
                visible_index += 1
            else:
                static_widget.update("")
                static_widget.styles.display = "none"

    def set_navigation_focus(
        self,
        visible_index: int,
        cursor: int,
        selection: tuple[int, int] | None,
    ) -> None:
        """Apply active-row navigation markers for visible output rows.

        Args:
            visible_index: Zero-based index among visible output rows.
            cursor: Cursor position within the row text.
            selection: Optional selected text bounds.

        """
        self._nav_active_visible_index = visible_index
        self._nav_cursor = cursor
        self._nav_selection = selection
        self._refresh_lines()

    def clear_navigation_focus(self) -> None:
        """Clear active-row navigation markers for output rows."""
        self._nav_active_visible_index = None
        self._nav_cursor = 0
        self._nav_selection = None
        self._refresh_lines()

    def _with_navigation_markers(self, text: str, visible_index: int) -> Text | str:
        """Return row text with cursor/selection markers when active.

        Args:
            text: Base row text.
            visible_index: Zero-based index among visible rows.

        Returns:
            Row text decorated with cursor and selection markers if active.

        """
        if self._nav_active_visible_index != visible_index:
            return text

        cursor = max(0, min(len(text), self._nav_cursor))
        selection = self._nav_selection
        row = Text(text)
        if selection is not None:
            sel_start, sel_end = selection
            sel_start = max(0, min(len(text), sel_start))
            sel_end = max(0, min(len(text), sel_end))
            if sel_start < sel_end:
                row.stylize(OUTPUT_SELECTION_STYLE, sel_start, sel_end)

        return Text.assemble(row[:cursor], "|", row[cursor:])
