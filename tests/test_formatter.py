"""Tests for ValueFormatter base conversion."""

from engine.formatter import ValueFormatter
from engine.types import ChunkSize, DisplayConfig, Endianness, Signedness


class TestFormatIntegerDecimal:
    """Integer formatting tests."""

    def test_format_integer_decimal(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(42, config)
        assert "integer" in result
        assert result["integer"] == "42"

    def test_format_negative_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(-17, config)
        assert result["integer"] == "-17"

    def test_format_integer_signed_byte_interpretation(self) -> None:
        """Signed mode should interpret 0xFF as -1 in byte-width integer display."""
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"integer"}),
            chunk_size=ChunkSize.BYTE,
            signedness=Signedness.SIGNED,
        )
        result = formatter.format(0xFF, config)
        assert result["integer"] == "-1"

    def test_format_integer_unsigned_byte_interpretation(self) -> None:
        """Unsigned mode should keep 0xFF as 255 in byte-width integer display."""
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"integer"}),
            chunk_size=ChunkSize.BYTE,
            signedness=Signedness.UNSIGNED,
        )
        result = formatter.format(0xFF, config)
        assert result["integer"] == "255"

    def test_format_integer_signed_little_endian_high_bit_interpretation(self) -> None:
        """Signed mode should follow displayed little-endian bytes for integer interpretation."""
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"integer"}),
            endianness=Endianness.LITTLE,
            signedness=Signedness.SIGNED,
        )
        result = formatter.format(0x01FC, config)
        assert result["integer"] == "-1023"

    def test_format_integer_unsigned_little_endian_high_bit_interpretation(self) -> None:
        """Unsigned mode should follow displayed little-endian bytes for integer interpretation."""
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"integer"}),
            endianness=Endianness.LITTLE,
            signedness=Signedness.UNSIGNED,
        )
        result = formatter.format(0x01FC, config)
        assert result["integer"] == "64513"

    def test_format_positive_bool_as_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(True, config)
        assert result["integer"] == "1"

    def test_format_negative_bool_as_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(False, config)
        assert result["integer"] == "0"


class TestFormatFloatDecimal:
    """Float formatting tests."""

    def test_format_float_decimal(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"float"}))
        result = formatter.format(3.14, config)
        assert "float" in result
        assert abs(float(result["float"]) - 3.14) < 0.01

    def test_format_integer_as_float(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"float"}))
        result = formatter.format(42, config)
        assert result["float"] == "42.0"

    def test_format_float_as_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(3.7, config)
        assert result["integer"] == "3"

    def test_format_bool_as_float(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"float"}))
        result = formatter.format(True, config)
        assert result["float"] == "1.0"


class TestFormatNonNumeric:
    """Non-numeric value formatting tests."""

    def test_format_string_as_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format("hello", config)
        assert "integer" in result
        assert result["integer"] == "<str> hello"

    def test_format_string_as_float(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"float"}))
        result = formatter.format("hello", config)
        assert result["float"] == "<str> hello"

    def test_format_none_as_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(None, config)
        assert result["integer"] == "<NoneType> None"


class TestFormatMultipleRows:
    """Multi-row formatting tests."""

    def test_format_integer_and_float_rows(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer", "float"}))
        result = formatter.format(42, config)
        assert result["integer"] == "42"
        assert result["float"] == "42.0"

    def test_format_float_value_integer_and_float_rows(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer", "float"}))
        result = formatter.format(3.7, config)
        assert result["integer"] == "3"
        assert abs(float(result["float"]) - 3.7) < 0.01


class TestFormatEdgeCases:
    """Edge case tests."""

    def test_format_zero_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(0, config)
        assert result["integer"] == "0"

    def test_format_zero_float(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"float"}))
        result = formatter.format(0.0, config)
        assert result["float"] == "0.0"

    def test_format_large_integer(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset({"integer"}))
        result = formatter.format(10**20, config)
        assert result["integer"] == str(10**20)

    def test_format_empty_visible_rows(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(visible_rows=frozenset())
        result = formatter.format(42, config)
        assert result == {}


class TestFormatBinary:
    """Binary formatting tests."""

    def test_format_binary_word(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"binary"}),
            chunk_size=ChunkSize.WORD,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x1234, config)
        assert result["binary"] == "0001001000110100"

    def test_format_binary_little_endian(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"binary"}),
            chunk_size=ChunkSize.WORD,
            endianness=Endianness.LITTLE,
        )
        result = formatter.format(0x1234, config)
        assert result["binary"] == "0011010000010010"

    def test_format_binary_byte(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"binary"}),
            chunk_size=ChunkSize.BYTE,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x12345678, config)
        assert result["binary"] == "00010010 00110100 01010110 01111000"

    def test_format_binary_dword(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"binary"}),
            chunk_size=ChunkSize.DWORD,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x12345678, config)
        assert result["binary"] == "00010010001101000101011001111000"

    def test_format_binary_nibble(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"binary"}),
            chunk_size=ChunkSize.NIBBLE,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0xFF, config)
        assert result["binary"] == "1111 1111"

    def test_format_signed_negative(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"binary"}),
            chunk_size=ChunkSize.BYTE,
            signedness=Signedness.SIGNED,
        )
        result = formatter.format(-1, config)
        assert result["binary"] == "11111111"


class TestFormatHex:
    """Hex formatting tests."""

    def test_format_hex_word(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"hex"}),
            chunk_size=ChunkSize.WORD,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x1234, config)
        assert result["hex"] == "1234"

    def test_format_hex_little_endian(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"hex"}),
            chunk_size=ChunkSize.WORD,
            endianness=Endianness.LITTLE,
        )
        result = formatter.format(0x1234, config)
        assert result["hex"] == "3412"

    def test_format_hex_byte(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"hex"}),
            chunk_size=ChunkSize.BYTE,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x12345678, config)
        assert result["hex"] == "12 34 56 78"

    def test_format_hex_nibble(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"hex"}),
            chunk_size=ChunkSize.NIBBLE,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x12345678, config)
        assert result["hex"] == "1 2 3 4 5 6 7 8"

    def test_format_hex_qword(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"hex"}),
            chunk_size=ChunkSize.QWORD,
            endianness=Endianness.BIG,
        )
        result = formatter.format(0x123456789ABCDEF0, config)
        assert result["hex"] == "123456789ABCDEF0"


class TestFormatAscii:
    """ASCII formatting tests."""

    def test_format_ascii(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"ascii"}),
            chunk_size=ChunkSize.BYTE,
        )
        result = formatter.format(0x414243, config)
        assert result["ascii"] == "ABC"

    def test_format_ascii_with_null(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"ascii"}),
            chunk_size=ChunkSize.BYTE,
        )
        result = formatter.format(0x410042, config)
        assert result["ascii"] == "A.B"

    def test_format_ascii_non_printable(self) -> None:
        formatter = ValueFormatter()
        config = DisplayConfig(
            visible_rows=frozenset({"ascii"}),
            chunk_size=ChunkSize.BYTE,
        )
        result = formatter.format(0x010203, config)
        assert "." in result["ascii"]
