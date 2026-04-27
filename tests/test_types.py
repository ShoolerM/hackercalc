"""Tests for display configuration types."""

from engine.types import ChunkSize, DisplayConfig, Endianness, Signedness


def test_chunk_size_values():
    assert ChunkSize.NIBBLE.bits == 4
    assert ChunkSize.BYTE.bits == 8
    assert ChunkSize.WORD.bits == 16
    assert ChunkSize.DWORD.bits == 32
    assert ChunkSize.QWORD.bits == 64


def test_endianness_values():
    assert Endianness.BIG.name == "BIG"
    assert Endianness.LITTLE.name == "LITTLE"
    assert Endianness.BIG.value == "big"
    assert Endianness.LITTLE.value == "little"


def test_signedness_values():
    assert Signedness.SIGNED.name == "SIGNED"
    assert Signedness.UNSIGNED.name == "UNSIGNED"
    assert Signedness.SIGNED.value == "signed"
    assert Signedness.UNSIGNED.value == "unsigned"


def test_display_config_defaults():
    config = DisplayConfig()
    assert config.chunk_size == ChunkSize.WORD
    assert config.endianness == Endianness.BIG
    assert config.signedness == Signedness.UNSIGNED
    assert config.visible_rows == frozenset({"integer", "binary", "hex"})


def test_with_row_make_visible():
    config = DisplayConfig()
    new_config = config.with_row("decimal", True)
    assert "decimal" in new_config.visible_rows
    assert "integer" in new_config.visible_rows


def test_with_row_make_invisible():
    config = DisplayConfig()
    new_config = config.with_row("binary", False)
    assert "binary" not in new_config.visible_rows
    assert "integer" in new_config.visible_rows


def test_with_row_toggle_already_visible():
    config = DisplayConfig()
    new_config = config.with_row("hex", False)
    reverted = new_config.with_row("hex", True)
    assert "hex" in reverted.visible_rows


def test_with_row_toggle_already_invisible():
    config = DisplayConfig()
    new_config = config.with_row("binary", False)
    reverted = new_config.with_row("binary", True)
    assert "binary" in reverted.visible_rows


def test_with_row_returns_new_instance():
    config = DisplayConfig()
    new_config = config.with_row("decimal", True)
    assert id(new_config) != id(config)
    assert config.visible_rows == frozenset({"integer", "binary", "hex"})


def test_with_chunk_size():
    config = DisplayConfig()
    new_config = config.with_chunk_size(ChunkSize.BYTE)
    assert new_config.chunk_size == ChunkSize.BYTE
    assert new_config.endianness == Endianness.BIG
    assert id(new_config) != id(config)


def test_with_chunk_size_preserves_visible_rows():
    config = DisplayConfig()
    new_config = config.with_chunk_size(ChunkSize.DWORD)
    assert new_config.visible_rows == config.visible_rows


def test_toggle_endianness_big_to_little():
    config = DisplayConfig()
    new_config = config.toggle_endianness()
    assert new_config.endianness == Endianness.LITTLE
    assert id(new_config) != id(config)


def test_toggle_endianness_little_to_big():
    config = DisplayConfig(endianness=Endianness.LITTLE)
    new_config = config.toggle_endianness()
    assert new_config.endianness == Endianness.BIG


def test_toggle_endianness_round_trip():
    config = DisplayConfig()
    toggled = config.toggle_endianness()
    back = toggled.toggle_endianness()
    assert back.endianness == config.endianness


def test_toggle_signedness_unsigned_to_signed():
    config = DisplayConfig()
    new_config = config.toggle_signedness()
    assert new_config.signedness == Signedness.SIGNED
    assert id(new_config) != id(config)


def test_toggle_signedness_signed_to_unsigned():
    config = DisplayConfig(signedness=Signedness.SIGNED)
    new_config = config.toggle_signedness()
    assert new_config.signedness == Signedness.UNSIGNED


def test_toggle_signedness_round_trip():
    config = DisplayConfig()
    toggled = config.toggle_signedness()
    back = toggled.toggle_signedness()
    assert back.signedness == config.signedness


def test_visible_rows_is_frozenset():
    config = DisplayConfig()
    assert isinstance(config.visible_rows, frozenset)


def test_immutable_visible_rows():
    config = DisplayConfig()
    original = config.visible_rows
    config.with_row("decimal", True)
    assert config.visible_rows == original
    assert "decimal" not in config.visible_rows


def test_all_methods_preserve_original_config():
    config = DisplayConfig()
    assert config.chunk_size == ChunkSize.WORD
    assert config.endianness == Endianness.BIG
    assert config.signedness == Signedness.UNSIGNED
    assert config.visible_rows == frozenset({"integer", "binary", "hex"})

    new = config.with_row("decimal", True)
    new = new.with_chunk_size(ChunkSize.BYTE)
    new = new.toggle_endianness()
    new = new.toggle_signedness()

    assert config.chunk_size == ChunkSize.WORD
    assert config.endianness == Endianness.BIG
    assert config.signedness == Signedness.UNSIGNED
    assert config.visible_rows == frozenset({"integer", "binary", "hex"})
