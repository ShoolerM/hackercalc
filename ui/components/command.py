"""Ex command input widget for HackerCalc."""

from typing import TYPE_CHECKING, cast

from textual import on
from textual.binding import Binding
from textual.widgets import Input

if TYPE_CHECKING:
    from ui.app import CalcApp


class ExCommandInput(Input):
    """Input widget docked at bottom for ex commands.

    Hidden by default, shown when in ex mode.
    """

    DEFAULT_PLACEHOLDER = ": "

    BINDINGS = [
        Binding("escape", "cancel_command", "Cancel", priority=True),
    ]

    def __init__(self) -> None:
        """Initialize with placeholder and id."""
        super().__init__(placeholder=self.DEFAULT_PLACEHOLDER, id="command")

    @on(Input.Submitted)
    def on_submitted(self, _event: Input.Submitted) -> None:
        """Handle command submission on Enter.

        Args:
            _event: Input submission event.

        """
        command = self.value.strip()
        if command:
            app = cast("CalcApp", self.app)
            result = app._execute_command(command)  # noqa: SLF001
            app.present_ex_command_result(result)
            app.set_mode("command")
            self.value = ""

    def action_cancel_command(self) -> None:
        """Exit ex command entry and return to command mode."""
        app = cast("CalcApp", self.app)
        app.set_mode("command")
        self.value = ""
