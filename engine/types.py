"""Types for display configuration."""

from dataclasses import dataclass, field
from enum import Enum, IntEnum


class ChunkSize(IntEnum):
    """Binary/hex display chunk sizes."""

    NIBBLE = 4
    BYTE = 8
    WORD = 16
    DWORD = 32
    QWORD = 64

    @property
    def bits(self) -> int:
        """Return the bit width of this chunk size."""
        return int(self)


class Endianness(Enum):
    """Byte order for binary/hex display."""

    BIG = "big"
    LITTLE = "little"


class Signedness(Enum):
    """Interpretation mode for binary/hex values."""

    SIGNED = "signed"
    UNSIGNED = "unsigned"


@dataclass(frozen=True)
class DisplayConfig:
    """Immutable snapshot of display settings."""

    chunk_size: ChunkSize = ChunkSize.WORD
    endianness: Endianness = Endianness.BIG
    signedness: Signedness = Signedness.UNSIGNED
    visible_rows: frozenset[str] = field(
        default_factory=lambda: frozenset({"integer", "binary", "hex"}),
    )

    def with_row(self, row: str, visible: bool) -> "DisplayConfig":
        """Return new config with row visibility toggled."""
        rows = set(self.visible_rows)
        if visible:
            rows.add(row)
        else:
            rows.discard(row)
        return DisplayConfig(
            chunk_size=self.chunk_size,
            endianness=self.endianness,
            signedness=self.signedness,
            visible_rows=frozenset(rows),
        )

    def with_chunk_size(self, chunk_size: ChunkSize) -> "DisplayConfig":
        """Return new config with updated chunk size."""
        return DisplayConfig(
            chunk_size=chunk_size,
            endianness=self.endianness,
            signedness=self.signedness,
            visible_rows=self.visible_rows,
        )

    def toggle_endianness(self) -> "DisplayConfig":
        """Return new config with endianness toggled."""
        return DisplayConfig(
            chunk_size=self.chunk_size,
            endianness=(Endianness.LITTLE if self.endianness == Endianness.BIG else Endianness.BIG),
            signedness=self.signedness,
            visible_rows=self.visible_rows,
        )

    def toggle_signedness(self) -> "DisplayConfig":
        """Return new config with signedness toggled."""
        return DisplayConfig(
            chunk_size=self.chunk_size,
            endianness=self.endianness,
            signedness=(
                Signedness.SIGNED if self.signedness == Signedness.UNSIGNED else Signedness.UNSIGNED
            ),
            visible_rows=self.visible_rows,
        )

    def with_endianness(self, endianness: Endianness) -> "DisplayConfig":
        """Return new config with specified endianness.

        Args:
            endianness: Target endianness.

        """
        return DisplayConfig(
            chunk_size=self.chunk_size,
            endianness=endianness,
            signedness=self.signedness,
            visible_rows=self.visible_rows,
        )

    def with_signedness(self, signedness: Signedness) -> "DisplayConfig":
        """Return new config with specified signedness.

        Args:
            signedness: Target signedness.

        """
        return DisplayConfig(
            chunk_size=self.chunk_size,
            endianness=self.endianness,
            signedness=signedness,
            visible_rows=self.visible_rows,
        )
