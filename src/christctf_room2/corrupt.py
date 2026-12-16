"""PNG header corruption, CRC calculation, and forensic reconstruction."""

import struct
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CORRUPTED_SIGNATURE = b"\x00" * 8
IHDR_TYPE = b"IHDR"
CORRUPTED_IHDR_TYPE = b"XXXX"
IHDR_TYPE_OFFSET = 12
IHDR_DATA_OFFSET = 16
IHDR_DATA_LENGTH = 13
IHDR_CRC_OFFSET = 29
IHDR_CRC_LENGTH = 4
CRC_DAMAGE_MASK = 0x00000001


def png_crc32(chunk_type: bytes, chunk_data: bytes) -> int:
    """Return PNG's standard CRC-32 over type followed by chunk payload."""
    if len(chunk_type) != 4:
        raise ValueError("PNG chunk type must contain exactly four bytes")
    return zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF


def inspect_ihdr(data: bytes) -> tuple[bytes, int]:
    if len(data) < IHDR_CRC_OFFSET + IHDR_CRC_LENGTH:
        raise ValueError("Artifact is too short to contain the IHDR chunk")
    length = struct.unpack(">I", data[8:12])[0]
    if length != IHDR_DATA_LENGTH:
        raise ValueError("First PNG chunk does not have the 13-byte IHDR payload")
    return data[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4], data[
        IHDR_DATA_OFFSET:IHDR_DATA_OFFSET + IHDR_DATA_LENGTH
    ]


def check_source_header(original: bytes) -> int:
    if not original.startswith(PNG_SIGNATURE):
        raise ValueError("Source does not have the PNG signature")
    chunk_type, chunk_data = inspect_ihdr(original)
    if chunk_type != IHDR_TYPE:
        raise ValueError("Source's first chunk is not IHDR")
    expected_crc = png_crc32(chunk_type, chunk_data)
    stored_crc = struct.unpack(">I", original[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4])[0]
    if stored_crc != expected_crc:
        raise ValueError("Source IHDR CRC is invalid")
    return expected_crc


def corrupt_png(original: bytes) -> bytes:
    """Zero the signature, replace IHDR type, and flip one CRC bit only."""
    expected_crc = check_source_header(original)
    damaged = bytearray(original)
    damaged[:8] = CORRUPTED_SIGNATURE
    damaged[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] = CORRUPTED_IHDR_TYPE
    damaged_crc = expected_crc ^ CRC_DAMAGE_MASK
    damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + IHDR_CRC_LENGTH] = struct.pack(">I", damaged_crc)
    return bytes(damaged)


def reconstruct_png(damaged: bytes) -> bytes:
    """Restore the known PNG fields and calculate the IHDR CRC from its contents."""
    if len(damaged) < IHDR_CRC_OFFSET + IHDR_CRC_LENGTH:
        raise ValueError("Artifact is too short to contain a PNG IHDR")
    if damaged[:8] != CORRUPTED_SIGNATURE:
        raise ValueError("Artifact does not contain the expected damaged signature")
    chunk_type, chunk_data = inspect_ihdr(damaged)
    if chunk_type != CORRUPTED_IHDR_TYPE:
        raise ValueError("Artifact does not contain the expected damaged IHDR type")

    repaired = bytearray(damaged)
    repaired[:8] = PNG_SIGNATURE
    repaired[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] = IHDR_TYPE
    corrected_crc = png_crc32(IHDR_TYPE, chunk_data)
    repaired[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + IHDR_CRC_LENGTH] = struct.pack(">I", corrected_crc)
    return bytes(repaired)
