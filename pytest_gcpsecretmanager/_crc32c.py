"""Pure-Python CRC32C (Castagnoli) implementation.

Avoids requiring the ``google-crc32c`` C extension at runtime.
"""

from __future__ import annotations

# CRC32C lookup table (Castagnoli polynomial 0x1EDC6F41)
_TABLE: list[int] = []


def _build_table() -> list[int]:
    table: list[int] = []
    for i in range(256):
        crc = i
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0x82F63B78
            else:
                crc >>= 1
        table.append(crc)
    return table


_TABLE = _build_table()


def crc32c(data: bytes) -> int:
    """Compute CRC32C checksum of *data*, returned as an unsigned 32-bit int."""
    crc = 0xFFFFFFFF
    for byte in data:
        crc = _TABLE[(crc ^ byte) & 0xFF] ^ (crc >> 8)
    return crc ^ 0xFFFFFFFF
