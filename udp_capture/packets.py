"""Select the wire-format parser independently of the game/season year."""
from f1 import packets as packets2025

from .vendor import packets2026

# The common 29-byte header has the same layout in both formats.
PacketHeader = packets2025.PacketHeader


def resolve(data: bytes):
    header = PacketHeader.from_buffer_copy(data)
    parsers = {2025: packets2025, 2026: packets2026}
    try:
        parser = parsers[header.packet_format]
    except KeyError:
        raise ValueError(f"Unsupported UDP format: {header.packet_format}") from None
    key = (header.packet_format, header.packet_version, header.packet_id)
    try:
        packet_type = parser.HEADER_FIELD_TO_PACKET_TYPE[key]
    except KeyError:
        raise ValueError(f"Unsupported UDP packet: {key}") from None
    expected = packet_type.size()
    if len(data) != expected:
        raise ValueError(
            f"UDP packet {key}: expected {expected} bytes, received {len(data)}"
        )
    return packet_type.unpack(data)
