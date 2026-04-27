"""Tests for the status bar component."""

from engine.types import DisplayConfig, Endianness, Signedness
from ui.components.status import StatusBar


def test_status_bar_is_widget() -> None:
    widget = StatusBar()
    assert widget is not None


def test_status_bar_shows_command_mode() -> None:
    widget = StatusBar()
    widget.set_mode("command")

    segments = widget.get_segments()
    assert any("COMMAND" in seg for seg in segments)


def test_status_bar_shows_normal_mode() -> None:
    widget = StatusBar()
    widget.set_mode("normal")

    segments = widget.get_segments()
    assert any("NORMAL" in seg for seg in segments)


def test_status_bar_shows_ex_mode() -> None:
    widget = StatusBar()
    widget.set_mode("ex")

    segments = widget.get_segments()
    assert any("EX" in seg for seg in segments)


def test_status_bar_shows_big_endianness() -> None:
    config = DisplayConfig(endianness=Endianness.BIG)
    widget = StatusBar()
    widget.set_config(config)

    segments = widget.get_segments()
    assert any("BIG" in seg for seg in segments)


def test_status_bar_shows_little_endianness() -> None:
    config = DisplayConfig(endianness=Endianness.LITTLE)
    widget = StatusBar()
    widget.set_config(config)

    segments = widget.get_segments()
    assert any("LITTLE" in seg for seg in segments)


def test_status_bar_shows_unsigned_signedness() -> None:
    config = DisplayConfig(signedness=Signedness.UNSIGNED)
    widget = StatusBar()
    widget.set_config(config)

    segments = widget.get_segments()
    assert any("UNSIGNED" in seg for seg in segments)


def test_status_bar_shows_signed_signedness() -> None:
    config = DisplayConfig(signedness=Signedness.SIGNED)
    widget = StatusBar()
    widget.set_config(config)

    segments = widget.get_segments()
    assert any("SIGNED" in seg for seg in segments)


def test_status_bar_shows_chunk_tabs() -> None:
    widget = StatusBar()

    segments = widget.get_segments()
    tab_text = " ".join(seg for seg in segments)
    assert "NIBBLE" in tab_text
    assert "BYTE" in tab_text
    assert "WORD" in tab_text
    assert "DWORD" in tab_text
    assert "QWORD" in tab_text


def test_status_bar_highlights_active_chunk() -> None:
    config = DisplayConfig()
    widget = StatusBar()
    widget.set_config(config)

    segments = widget.get_segments()
    combined = "".join(segments)
    # Active chunk (WORD by default) is wrapped in brackets.
    assert "[WORD]" in combined


def test_status_bar_reactive_to_config() -> None:
    widget = StatusBar()

    widget.set_config(DisplayConfig(endianness=Endianness.BIG))
    segments = widget.get_segments()
    assert any("BIG" in seg for seg in segments)

    widget.set_config(DisplayConfig(endianness=Endianness.LITTLE))
    segments = widget.get_segments()
    assert any("LITTLE" in seg for seg in segments)


def test_status_bar_reactive_to_mode() -> None:
    widget = StatusBar()

    widget.set_mode("normal")
    segments = widget.get_segments()
    assert any("NORMAL" in seg for seg in segments)

    widget.set_mode("command")
    segments = widget.get_segments()
    assert any("COMMAND" in seg for seg in segments)
