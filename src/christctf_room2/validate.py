"""Structural, CRC, pixel, clue, and release validation."""

from io import BytesIO
import re
import struct
import zlib

from PIL import Image

from .corrupt import (
    CORRUPTED_IHDR_TYPE,
    CORRUPTED_SIGNATURE,
    CRC_DAMAGE_MASK,
    IHDR_CRC_OFFSET,
    IHDR_DATA_LENGTH,
    IHDR_TYPE,
    IHDR_TYPE_OFFSET,
    PNG_SIGNATURE,
    check_source_header,
    png_crc32,
    reconstruct_png,
)
from .image import CANVAS_SIZE, _cell_center, decode_route

_SITE_CORE = (27, 70, 83)


def validate_png(data: bytes) -> list[tuple[bytes, int]]:
    """Parse chunks, check every CRC, and reject malformed/trailing data."""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Invalid PNG signature")
    chunks: list[tuple[bytes, int]] = []
    offset = len(PNG_SIGNATURE)
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError("Truncated PNG chunk header")
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        chunk_type = data[offset + 4:offset + 8]
        payload_end = offset + 8 + length
        chunk_end = payload_end + 4
        if chunk_end > len(data):
            raise ValueError(f"Truncated {chunk_type!r} chunk")
        stored_crc = struct.unpack(">I", data[payload_end:chunk_end])[0]
        computed_crc = zlib.crc32(data[offset + 4:payload_end]) & 0xFFFFFFFF
        if stored_crc != computed_crc:
            raise ValueError(f"Invalid CRC for {chunk_type.decode('ascii', 'replace')} chunk")
        chunks.append((chunk_type, length))
        offset = chunk_end
        if chunk_type == b"IEND":
            if length != 0:
                raise ValueError("IEND chunk must have an empty payload")
            if offset != len(data):
                raise ValueError("Unexpected bytes after IEND")
            break
    if not chunks or chunks[0] != (IHDR_TYPE, IHDR_DATA_LENGTH):
        raise ValueError("PNG must begin with a 13-byte IHDR chunk")
    if chunks[-1][0] != b"IEND":
        raise ValueError("PNG is missing its IEND chunk")
    if sum(chunk_type == b"IHDR" for chunk_type, _ in chunks) != 1:
        raise ValueError("PNG must contain exactly one IHDR chunk")
    return chunks


def validate_original_image(data: bytes, flag_suffix: str, site_cells: list[tuple[int, int]]) -> None:
    chunks = validate_png(data)
    chunk_types = [chunk_type for chunk_type, _ in chunks]
    if (
        not chunk_types
        or chunk_types[0] != b"IHDR"
        or chunk_types[-1] != b"IEND"
        or len(chunk_types) < 3
        or any(chunk_type != b"IDAT" for chunk_type in chunk_types[1:-1])
    ):
        raise ValueError("Generated map must contain IHDR, one or more IDAT chunks, and IEND")
    with Image.open(BytesIO(data)) as image:
        image.verify()
    with Image.open(BytesIO(data)) as image:
        if image.size != CANVAS_SIZE or image.mode != "RGB":
            raise ValueError("Unexpected map dimensions or color mode")
        if image.info:
            raise ValueError("PNG contains unexpected metadata")
        pixels = image.convert("RGB")
        if decode_route(site_cells) != flag_suffix:
            raise ValueError("Survey route does not decode to the configured flag suffix")
        for cell in site_cells:
            if pixels.getpixel(_cell_center(*cell)) != _SITE_CORE:
                raise ValueError(f"Survey anomaly is not visible at grid cell {cell}")
        if flag_suffix.encode("ascii") in data or b"CHRISTCTF{" in data:
            raise ValueError("Flag material is present as plaintext in image bytes")


def validate_corruption(original: bytes, damaged: bytes) -> None:
    expected_crc = check_source_header(original)
    if len(original) != len(damaged):
        raise ValueError("Corruption changed the artifact length")
    if damaged[:8] != CORRUPTED_SIGNATURE:
        raise ValueError("PNG signature was not fully corrupted")
    if damaged[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] != CORRUPTED_IHDR_TYPE:
        raise ValueError("IHDR type was not replaced with XXXX")
    damaged_crc = struct.unpack(">I", damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4])[0]
    if damaged_crc != expected_crc ^ CRC_DAMAGE_MASK:
        raise ValueError("IHDR CRC was not corrupted by the defined one-bit change")
    expected_changed = set(range(8)) | set(range(12, 16)) | {32}
    changed = {index for index, (before, after) in enumerate(zip(original, damaged)) if before != after}
    if changed != expected_changed:
        raise ValueError(f"Unexpected modified offsets: {sorted(changed ^ expected_changed)}")
    recovered = reconstruct_png(damaged)
    if recovered != original:
        raise ValueError("Reconstruction did not reproduce the original bytes")
    validate_png(recovered)


def validate_flag_suffix(flag_suffix: str) -> None:
    if not isinstance(flag_suffix, str) or not re.fullmatch(r"[A-Z]{3,25}", flag_suffix):
        raise ValueError("Private flag suffix must contain 3 to 25 uppercase letters")
