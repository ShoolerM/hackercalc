"""Informational overlay pane for temporary ex command output."""

from textual.widgets import Static


class InfoPane(Static):
    """Overlay pane for showing temporary informational text.

    This widget is intentionally generic so any ex command can display
    user-facing informational output without polluting the history log.
    """

    DEFAULT_CSS = """
    InfoPane {
        layer: overlay;
        dock: top;
        width: 1fr;
        height: auto;
        margin: 1 2;
        padding: 1 2;
        border: round $accent;
        background: $panel;
        color: $text;
        display: none;
    }
    """

    def __init__(self) -> None:
        """Initialize the pane with no visible message."""
        super().__init__("", id="info-pane", markup=False)
        self._message: str = ""

    @property
    def message(self) -> str:
        """Return the currently displayed message text."""
        return self._message

    def show_message(self, message: str, *, focus: bool = True) -> None:
        """Show an informational message in the overlay.

        Args:
            message: Text to display.
            focus: Whether the pane should take keyboard focus.

        """
        self._message = message
        self.update(message)
        self.styles.display = "block"
        if focus:
            self.focus()

    def hide_message(self) -> None:
        """Hide the info pane and clear its content."""
        self._message = ""
        self.update("")
        self.styles.display = "none"
