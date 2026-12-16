"""PNG corruption and inverse transformation for the build pipeline."""

from pathlib import Path
import struct
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CORRUPTED_SIGNATURE = b"\x00" * 8
IHDR_TYPE = b"IHDR"
CORRUPTED_IHDR_TYPE = b"XXXX"
IHDR_TYPE_OFFSET = 12
IHDR_CRC_OFFSET = 29
IHDR_DATA_LENGTH = 13


def check_source_header(data: bytes) -> None:
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Source does not have the PNG signature")
    if len(data) < 33 or struct.unpack(">I", data[8:12])[0] != IHDR_DATA_LENGTH:
        raise ValueError("Source does not begin with a 13-byte IHDR chunk")
    if data[12:16] != IHDR_TYPE:
        raise ValueError("Source's first chunk is not IHDR")
    expected_crc = zlib.crc32(data[12:29]) & 0xFFFFFFFF
    actual_crc = struct.unpack(">I", data[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4])[0]
    if expected_crc != actual_crc:
        raise ValueError("Source IHDR CRC is invalid")


def corrupt_png(original: bytes) -> bytes:
    """Apply exactly the signature and IHDR-type changes to a valid source."""
    check_source_header(original)
    damaged = bytearray(original)
    damaged[:8] = CORRUPTED_SIGNATURE
    damaged[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] = CORRUPTED_IHDR_TYPE
    if struct.unpack(">I", damaged[8:12])[0] != IHDR_DATA_LENGTH:
        raise AssertionError("Corruption unexpectedly changed the IHDR length")
    return bytes(damaged)


def reconstruct_png(damaged: bytes) -> bytes:
    """Restore only the two known damaged fields in a challenge artifact."""
    if len(damaged) < 33:
        raise ValueError("Artifact is too short to contain a PNG IHDR")
    if damaged[:8] != CORRUPTED_SIGNATURE:
        raise ValueError("Artifact does not contain the expected damaged signature")
    if damaged[8:12] != struct.pack(">I", IHDR_DATA_LENGTH):
        raise ValueError("Artifact has an unexpected first chunk length")
    if damaged[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] != CORRUPTED_IHDR_TYPE:
        raise ValueError("Artifact does not contain the expected damaged IHDR type")
    repaired = bytearray(damaged)
    repaired[:8] = PNG_SIGNATURE
    repaired[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] = IHDR_TYPE
    return bytes(repaired)


def corrupt_file(original_path: Path, evidence_path: Path) -> None:
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_bytes(corrupt_png(original_path.read_bytes()))
