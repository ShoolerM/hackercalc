"""Status bar widget for HackerCalc."""

from textual.content import Content
from textual.widget import Widget

from engine.types import ChunkSize, DisplayConfig, Endianness, Signedness

# Maps ChunkSize enum members to display keys and full names.
CHUNK_KEY_MAP: dict[ChunkSize, tuple[str, str]] = {
    ChunkSize.NIBBLE: ("n", "NIBBLE"),
    ChunkSize.BYTE: ("b", "BYTE"),
    ChunkSize.WORD: ("w", "WORD"),
    ChunkSize.DWORD: ("d", "DWORD"),
    ChunkSize.QWORD: ("q", "QWORD"),
}

# Ordered for display left-to-right.
CHUNK_ORDER = [ChunkSize.NIBBLE, ChunkSize.BYTE, ChunkSize.WORD, ChunkSize.DWORD, ChunkSize.QWORD]


class StatusBar(Widget):
    """Status bar showing mode, chunk size, endianness, and signedness.

    Docked at bottom of the screen. The active chunk size is highlighted
    with reverse video. Updated by calling set_mode() and set_config().
    """

    DEFAULT_CSS = """
    StatusBar {
        dock: bottom;
        height: 1;
        background: blue;
        color: white;
    }
    """

    def __init__(self) -> None:
        """Initialize with default state."""
        super().__init__(id="status-bar")
        self._current_mode: str = "command"
        self._config: DisplayConfig = DisplayConfig()

    @property
    def current_mode(self) -> str:
        """Return current mode."""
        return self._current_mode

    @property
    def config(self) -> DisplayConfig:
        """Return current display config."""
        return self._config

    def set_mode(self, mode: str) -> None:
        """Set the current mode and refresh the display.

        Args:
            mode: One of 'normal', 'command', or 'ex'.

        """
        self._current_mode = mode
        self.refresh()

    def set_config(self, config: DisplayConfig) -> None:
        """Set the display configuration and refresh the display.

        Args:
            config: Display configuration.

        """
        self._config = config
        self.refresh()

    def get_segments(self) -> list[str]:
        """Get status bar text segments without markup.

        Used by tests to verify content without parsing markup.

        Returns:
            List of plain-text segments for the status bar.

        """
        mode_label = self._mode_label()
        chunk_label = self._chunk_label_plain()
        endian_label = self._endian_label()
        signed_label = self._signed_label()

        return [
            f" [{mode_label}]",
            f" {chunk_label}",
            f" {endian_label}",
            f" {signed_label}",
        ]

    def render(self) -> Content:
        """Render the status bar with Rich markup highlighting the active chunk.

        Returns:
            Content with mode, highlighted active chunk size, endianness, and signedness.

        """
        mode = self._mode_label()
        chunk = self._chunk_label_markup()
        endian = self._endian_label()
        signed = self._signed_label()
        return Content.from_markup(f" \\[{mode}]  {chunk}  {endian}  {signed}")

    def _mode_label(self) -> str:
        """Return the mode label string."""
        if self._current_mode == "normal":
            return "NORMAL"
        if self._current_mode == "command":
            return "COMMAND"
        return "EX"

    def _chunk_label_plain(self) -> str:
        """Return chunk tabs as plain text, with the active one bracketed.

        Returns:
            Space-separated chunk keys, active one wrapped in square brackets.

        """
        parts = []
        for chunk in CHUNK_ORDER:
            _, name = CHUNK_KEY_MAP[chunk]
            if chunk == self._config.chunk_size:
                parts.append(f"[{name}]")
            else:
                parts.append(name)
        return " ".join(parts)

    def _chunk_label_markup(self) -> str:
        """Return chunk tabs as Rich markup, with the active one reverse-highlighted.

        Returns:
            Space-separated chunk names, active one wrapped in bold reverse markup.

        """
        parts = []
        for chunk in CHUNK_ORDER:
            _, name = CHUNK_KEY_MAP[chunk]
            if chunk == self._config.chunk_size:
                parts.append(f"[bold reverse] {name} [/bold reverse]")
            else:
                parts.append(name)
        return "  ".join(parts)

    def _endian_label(self) -> str:
        """Return the endianness label string."""
        if self._config.endianness == Endianness.BIG:
            return "BIG"
        return "LITTLE"

    def _signed_label(self) -> str:
        """Return the signedness label string."""
        if self._config.signedness == Signedness.SIGNED:
            return "SIGNED"
        return "UNSIGNED"
