"""Structural and visual validation for generated challenge artifacts."""

from pathlib import Path
import struct
import zlib

from PIL import Image

from .corrupt import (
    CORRUPTED_IHDR_TYPE,
    CORRUPTED_SIGNATURE,
    IHDR_CRC_OFFSET,
    IHDR_DATA_LENGTH,
    IHDR_TYPE,
    IHDR_TYPE_OFFSET,
    PNG_SIGNATURE,
    check_source_header,
    reconstruct_png,
)
from .image import FLAG_COLOR, flag_origin, flag_pixel_positions


def validate_png(data: bytes) -> list[tuple[bytes, int]]:
    """Parse every chunk and validate its CRC; reject truncation and trailing bytes."""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Invalid PNG signature")
    chunks: list[tuple[bytes, int]] = []
    offset = len(PNG_SIGNATURE)
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError("Truncated PNG chunk header")
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        chunk_type = data[offset + 4:offset + 8]
        end = offset + 12 + length
        if end > len(data):
            raise ValueError(f"Truncated {chunk_type!r} chunk")
        payload_end = offset + 8 + length
        stored_crc = struct.unpack(">I", data[payload_end:payload_end + 4])[0]
        computed_crc = zlib.crc32(data[offset + 4:payload_end]) & 0xFFFFFFFF
        if stored_crc != computed_crc:
            raise ValueError(f"Invalid CRC for {chunk_type.decode('ascii', 'replace')} chunk")
        chunks.append((chunk_type, length))
        offset = end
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
    if sum(1 for chunk_type, _ in chunks if chunk_type == b"IHDR") != 1:
        raise ValueError("PNG must contain exactly one IHDR chunk")
    return chunks


def validate_image(data: bytes, flag: str) -> None:
    chunks = validate_png(data)
    if [chunk_type for chunk_type, _ in chunks] != [b"IHDR", b"IDAT", b"IEND"]:
        raise ValueError("Generated evidence must contain only IHDR, IDAT, and IEND")

    from io import BytesIO

    with Image.open(BytesIO(data)) as image:
        image.verify()
    with Image.open(BytesIO(data)) as image:
        if image.size != (900, 200) or image.mode != "RGB":
            raise ValueError("Unexpected evidence image dimensions or color mode")
        if image.info:
            raise ValueError("Unexpected image metadata is present")
        pixels = image.convert("RGB")
        for coordinate in flag_pixel_positions(flag, flag_origin(flag)):
            if pixels.getpixel(coordinate) != FLAG_COLOR:
                raise ValueError("Flag glyph pixels are missing from the rendered image")
    if flag.encode("ascii") in data:
        raise ValueError("Flag is present as plaintext in PNG bytes")


def validate_corruption(original: bytes, damaged: bytes) -> None:
    check_source_header(original)
    if len(original) != len(damaged):
        raise ValueError("Corruption changed the artifact length")
    if damaged[:8] != CORRUPTED_SIGNATURE:
        raise ValueError("PNG signature was not fully corrupted")
    if damaged[IHDR_TYPE_OFFSET:IHDR_TYPE_OFFSET + 4] != CORRUPTED_IHDR_TYPE:
        raise ValueError("IHDR type was not replaced with XXXX")
    if damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4] != original[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4]:
        raise ValueError("IHDR CRC was unexpectedly modified")
    differing_offsets = [index for index, pair in enumerate(zip(original, damaged)) if pair[0] != pair[1]]
    expected = list(range(8)) + list(range(IHDR_TYPE_OFFSET, IHDR_TYPE_OFFSET + 4))
    if differing_offsets != expected:
        raise ValueError(f"Unexpected modified offsets: {differing_offsets}")
    if reconstruct_png(damaged) != original:
        raise ValueError("Restoring the damaged fields did not reproduce the source")
