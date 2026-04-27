"""Base conversion and formatting for numeric values."""

from engine.types import DisplayConfig, Endianness, Signedness


class ValueFormatter:
    """Convert numeric values to multiple display formats."""

    def format(self, value: object, config: DisplayConfig) -> dict[str, str]:
        """Format a value according to visible rows.

        Args:
            value: Python expression result.
            config: Display configuration.

        Returns:
            Dict mapping row names to formatted strings.

        """
        result: dict[str, str] = {}
        for row in config.visible_rows:
            if row == "integer":
                result["integer"] = self._format_integer(value, config)
            elif row == "float":
                result["float"] = self._format_float(value)
            elif row == "binary":
                result["binary"] = self._format_binary(value, config)
            elif row == "hex":
                result["hex"] = self._format_hex(value, config)
            elif row == "ascii":
                result["ascii"] = self._format_ascii(value, config)
        return result

    def _format_integer(self, value: object, config: DisplayConfig) -> str:
        """Format as base 10 integer.

        Formats bools as 1/0, ints as-is, floats truncated to int, and non-numeric types with type info.

        Args:
            value: The value to format.
            config: Display configuration used for signed interpretation.

        Returns:
            A string representation of the integer format.

        """
        numeric_value: int | None = None

        if isinstance(value, bool):
            return str(int(value))
        if isinstance(value, int):
            numeric_value = value
        elif isinstance(value, float):
            numeric_value = int(value)

        if numeric_value is not None:
            if numeric_value >= 0:
                byte_width: int = numeric_value.bit_length()
                byte_width: int = ((byte_width + 7) // 8) * 8 or 8
                bytes_arr: list[int] = self._get_byte_array(numeric_value, byte_width)
                if config.endianness == Endianness.LITTLE:
                    bytes_arr.reverse()

                interpreted = int.from_bytes(
                    bytes(bytes_arr),
                    byteorder="big",
                    signed=(config.signedness == Signedness.SIGNED),
                )
                return str(interpreted)
            return str(numeric_value)
        return f"<{type(value).__name__}> {value}"

    def _format_float(self, value: object) -> str:
        """Format as base 10 float.

        Formats bools as 1.0/0.0, ints as float with .0, floats as-is,
        and non-numeric types with type info.

        Args:
            value: The value to format.

        Returns:
            A string representation of the float format.

        """
        if isinstance(value, (bool, int)):
            return f"{float(value):.1f}"
        if isinstance(value, float):
            return str(value)
        return f"<{type(value).__name__}> {value}"

    def _get_byte_array(self, value: object, bits: int) -> list[int]:
        """Convert value to byte array with specified bit width.

        Args:
            value: Numeric value.
            bits: Total bit width (4, 8, 16, 32, 64).

        Returns:
            List of byte values, MSB first.

        """
        int_val = int(value) if isinstance(value, (bool, int, float)) else 0
        if bits == 4:
            int_val = int_val & 0xF
        elif bits == 8:
            int_val = int_val & 0xFF
        elif bits == 16:
            int_val = int_val & 0xFFFF
        elif bits == 32:
            int_val = int_val & 0xFFFFFFFF
        elif bits == 64:
            int_val = int_val & 0xFFFFFFFFFFFFFFFF
        byte_length = (bits + 7) // 8
        return [(int_val >> (8 * i)) & 0xFF for i in range(byte_length - 1, -1, -1)]

    def _format_binary(self, value: object, config: DisplayConfig) -> str:
        """Format as binary with chunking and endianness.

        Args:
            value: Numeric value.
            config: Display configuration with chunk size and endianness.

        Returns:
            Binary string with space-separated chunks per config.

        """
        int_val = int(value) if isinstance(value, (bool, int, float)) else 0
        if config.signedness == Signedness.SIGNED and int_val < 0:
            byte_val = int_val & 0xFF
        else:
            byte_val = int_val

        byte_width = byte_val.bit_length()
        byte_width = ((byte_width + 7) // 8) * 8 or 8
        bytes_arr = self._get_byte_array(value, byte_width)

        if config.endianness == Endianness.LITTLE:
            bytes_arr = bytes_arr[::-1]

        full_binary = "".join(f"{b:08b}" for b in bytes_arr)

        chunk_bits = int(config.chunk_size)
        if chunk_bits == 4:
            return " ".join(full_binary[i : i + 4] for i in range(0, len(full_binary), 4))
        if chunk_bits == 8:
            return " ".join(full_binary[i : i + 8] for i in range(0, len(full_binary), 8))
        if chunk_bits == 16:
            return " ".join(full_binary[i : i + 16] for i in range(0, len(full_binary), 16))
        if chunk_bits == 32:
            return " ".join(full_binary[i : i + 32] for i in range(0, len(full_binary), 32))
        return full_binary

    def _format_hex(self, value: object, config: DisplayConfig) -> str:
        """Format as hex with chunking and endianness.

        Args:
            value: Numeric value.
            config: Display configuration with chunk size and endianness.

        Returns:
            Hex string with space-separated chunks per config.

        """
        int_val = int(value) if isinstance(value, (bool, int, float)) else 0
        if config.signedness == Signedness.SIGNED and int_val < 0:
            byte_val = int_val & 0xFF
        else:
            byte_val = int_val

        byte_width = byte_val.bit_length()
        byte_width = ((byte_width + 7) // 8) * 8 or 8
        bytes_arr = self._get_byte_array(value, byte_width)

        if config.endianness == Endianness.LITTLE:
            bytes_arr = bytes_arr[::-1]

        chunk_bits = int(config.chunk_size)
        if chunk_bits == 4:
            # Each nibble (4 bits) is displayed as a single hex digit, separated by spaces.
            nibbles = []
            for b in bytes_arr:
                nibbles.append(f"{(b >> 4) & 0xF:X}")
                nibbles.append(f"{b & 0xF:X}")
            return " ".join(nibbles)
        if chunk_bits == 8:
            return " ".join(f"{b:02X}" for b in bytes_arr)
        if chunk_bits == 16:
            padded = bytes_arr + [0] * ((2 - len(bytes_arr) % 2) % 2)
            return " ".join(
                f"{(padded[i] << 8) | padded[i + 1]:04X}" for i in range(0, len(padded), 2)
            )
        if chunk_bits == 32:
            padded = bytes_arr + [0] * ((4 - len(bytes_arr) % 4) % 4)
            chunks = []
            for i in range(0, len(padded), 4):
                combined = (
                    (padded[i] << 24) | (padded[i + 1] << 16) | (padded[i + 2] << 8) | padded[i + 3]
                )
                chunks.append(f"{combined:08X}")
            return " ".join(chunks)
        return "".join(f"{b:02X}" for b in bytes_arr)

    def _format_ascii(self, value: object, config: DisplayConfig) -> str:
        """Format as ASCII character representation.

        Non-printable characters shown as '.' for readability.
        """
        int_val = int(value) if isinstance(value, (bool, int, float)) else 0
        byte_width = int_val.bit_length()
        byte_width = ((byte_width + 7) // 8) * 8 or 8
        bytes_arr = self._get_byte_array(value, byte_width)

        if config.endianness == Endianness.LITTLE:
            bytes_arr = bytes_arr[::-1]

        chars = []
        for b in bytes_arr:
            if 0x20 <= b <= 0x7E:
                chars.append(chr(b))
            else:
                chars.append(".")
        return "".join(chars)
