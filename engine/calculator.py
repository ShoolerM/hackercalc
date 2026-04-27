"""Python expression evaluation with state management."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HistoryEntry:
    """Immutable record of an evaluated expression."""

    expression: str
    result: object


class CalculatorEngine:
    """Evaluate Python expressions with persistent state."""

    def __init__(self) -> None:
        """Initialize with empty namespace and history."""
        self._namespace: dict[str, object] = {
            "__builtins__": __builtins__,
        }
        self._history: list[HistoryEntry] = []

    def evaluate(self, expression: str) -> object:
        """Evaluate a Python expression or statement and return the result.

        Args:
            expression: Python expression or assignment string.

        Returns:
            Evaluation result (None for assignments).

        Raises:
            Exception: If expression evaluation fails.

        """
        code = compile(expression, "<calc>", "exec")
        if " = " in expression:
            exec(code, self._namespace)  # noqa: S102
            result = None
        else:
            code = compile(expression, "<calc>", "eval")
            result = eval(code, self._namespace)  # noqa: S307
        self._history.append(HistoryEntry(expression=expression, result=result))
        return result

    def clear(self) -> None:
        """Reset the Python namespace and history."""
        self._namespace = {"__builtins__": __builtins__}
        self._history.clear()

    def get_history(self) -> list[HistoryEntry]:
        """Return evaluation history.

        Returns:
            List of history entries, oldest first.

        """
        return list(self._history)
