"""History log widget that keeps aligned rows responsive during resizes."""

from typing import TYPE_CHECKING, cast

from textual.events import Resize
from textual.widgets import RichLog

if TYPE_CHECKING:
    from ui.app import CalcApp


class HistoryLog(RichLog):
    """RichLog variant that rerenders aligned rows after viewport resizes.

    HackerCalc history uses right-aligned output rows. Those rows need to be
    written again when the history viewport width changes so the alignment stays
    correct at the new terminal size.
    """

    def __init__(self) -> None:
        """Initialize the history log with a shrinkable minimum width."""
        super().__init__(id="history", min_width=1)

    def on_resize(self, event: Resize) -> None:
        """Rerender history rows after the widget width changes.

        Args:
            event: Resize event for the history widget.

        Returns:
            None

        """
        super().on_resize(event)
        app = cast("CalcApp", self.app)
        self.call_after_refresh(app._refresh_history_for_current_layout)  # noqa: SLF001
