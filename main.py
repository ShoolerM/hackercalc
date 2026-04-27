"""Entry point for HackerCalc."""

from ui.app import CalcApp


def run() -> None:
    """Run the HackerCalc application."""
    CalcApp().run()


if __name__ == "__main__":
    run()
