"""Expression input widget for HackerCalc."""

from textual import on
from textual.binding import Binding
from textual.widgets import Input

QUICK_TOGGLE_KEYS = {
    "D": ("integer", True),
    "B": ("binary", True),
    "H": ("hex", True),
    "A": ("ascii", True),
    "I": ("integer", False),
    "F": ("float", False),
}


class ExpressionInput(Input):
    """Input widget for Python expressions.

    Evaluates expressions on Enter and supports quick row toggles.
    """

    DEFAULT_PLACEHOLDER = "> "

    BINDINGS = [
        Binding("escape", "switch_to_command_mode", "Command Mode", priority=True),
    ]

    def __init__(self) -> None:
        """Initialize with placeholder and id."""
        super().__init__(placeholder=self.DEFAULT_PLACEHOLDER, id="expression")
        self._test_value: str = ""

    @on(Input.Submitted)
    def on_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission on Enter.

        Captures the input value and delegates evaluation to the parent app.

        Args:
            event: Input submission event.

        """
        self._test_value = event.control.value
        app = self.app
        if hasattr(app, "_evaluate_input"):
            app._evaluate_input()  # noqa: SLF001  # ty: ignore[call-non-callable]
        self.value = ""

    def action_switch_to_command_mode(self) -> None:
        """Switch from normal input editing back to command mode."""
        app = self.app
        if hasattr(app, "set_mode"):
            app.set_mode("command")  # ty: ignore[call-non-callable]
