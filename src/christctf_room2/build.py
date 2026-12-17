"""Reproducible challenge build with private inputs and outputs kept outside Git."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import zipfile

from .corrupt import (
    IHDR_CRC_OFFSET,
    PNG_SIGNATURE,
    check_source_header,
    corrupt_png,
    reconstruct_png,
)
from .image import decode_route, render_satellite_image
from .validate import (
    validate_corruption,
    validate_flag_suffix,
    validate_original_image,
    validate_png,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_NAME = "christctf-room2.zip"
PLAYER_FILES = (
    "archive_07",
    "README.txt",
    "hints/hint1.txt",
    "hints/hint2.txt",
    "hints/hint3.txt",
)


def _external_path(path: Path, repository_root: Path, label: str) -> Path:
    resolved = path.expanduser().resolve()
    root = repository_root.resolve()
    if resolved == root or root in resolved.parents:
        raise ValueError(f"{label} must be stored outside the public repository")
    return resolved


def _load_config(config_path: Path, repository_root: Path) -> dict:
    config_path = _external_path(config_path, repository_root, "Private build config")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Private config must be a JSON object")
    if set(config) != {"flag_suffix", "site_cells", "seed"}:
        raise ValueError("Private config must contain only flag_suffix, site_cells, and seed")
    validate_flag_suffix(config["flag_suffix"])
    cells = config["site_cells"]
    if not isinstance(cells, list) or not all(
        isinstance(cell, list)
        and len(cell) == 2
        and all(isinstance(value, int) and not isinstance(value, bool) for value in cell)
        for cell in cells
    ):
        raise ValueError("site_cells must be a list of [row, column] integer pairs")
    normalized_cells = [tuple(cell) for cell in cells]
    if decode_route(normalized_cells) != config["flag_suffix"]:
        raise ValueError("Private route does not decode to its configured flag suffix")
    if not isinstance(config["seed"], int) or isinstance(config["seed"], bool):
        raise ValueError("seed must be an integer")
    return {**config, "site_cells": normalized_cells}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _answer_key(
    flag_suffix: str,
    cells: list[tuple[int, int]],
    original: bytes,
    damaged: bytes,
    expected_crc: int,
) -> str:
    damaged_crc = int.from_bytes(damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4], "big")
    expected_chunks = []
    offset = len(PNG_SIGNATURE)
    while offset + 12 <= len(original):
        length = struct.unpack(">I", original[offset:offset + 4])[0]
        chunk_type = original[offset + 4:offset + 8]
        expected_chunks.append((chunk_type, offset, length))
        offset += length + 12
        if chunk_type == b"IEND":
            break
    chunk_listing = []
    for chunk_type, chunk_offset, length in expected_chunks:
        chunk_listing.append(
            f"  chunk {chunk_type.decode('ascii')} at offset 0x{chunk_offset:05x}, length {length}"
        )
        if chunk_type == b"IHDR":
            width = int.from_bytes(original[16:20], "big")
            height = int.from_bytes(original[20:24], "big")
            chunk_listing.append(
                f"    {width} x {height} image, 24-bit RGB, non-interlaced"
            )
    chunk_listing_text = "\n".join(chunk_listing)
    decoded_cells = "\n".join(
        f"- Row {row}, column {column} → {letter}"
        for (row, column), letter in zip(cells, flag_suffix)
    )
    return f"""# Private solution — CHRISTCTF Room 2

Do not commit, publish, or include this file in the player archive.

## Flag and visual clue

Flag: `CHRISTCTF{{{flag_suffix}}}`

The site route uses row/column coordinates in reading order. The standard
5×5 Polybius square omits J (I/J share a cell):

{decoded_cells}

The resulting letters are `{flag_suffix}`.

## Story conclusion

The chronology in the incident briefing is the first inconsistency: the
receiver recorded the incomplete transfer after the shutdown time in the
official report. The recovered survey then shows that the final packet carried
an ordered, intentionally marked route and a message, not merely an
uninterpretable image. Together these findings make a routine unattended
thermal shutdown an inadequate explanation. The defensible conclusion is
that the final transfer was deliberate and that the official report omits
the station's last communication; the available artifact does not establish
who initiated the shutdown or why.

## Investigation and reconstruction

1. Preserve the supplied `archive_07`. `file archive_07` reports generic
   data because the signature is damaged. Inspect the first 40 bytes with
   `xxd -g 1 -l 40 archive_07`; the intact length and IHDR payload fields
   still establish the expected PNG structure.
2. A PNG chunk is length (4-byte big-endian), type (4 bytes), data, and
   CRC-32 (4 bytes). The first chunk has a 13-byte IHDR data block. The
   signature is at bytes 0–7, type at 12–15, data at 16–28, and stored CRC at
   29–32 (zero-based offsets).
3. PNG CRC-32 uses the standard reflected CRC-32/ISO-HDLC convention: width
   32, polynomial 0x04C11DB7 (reflected implementation polynomial
   0xEDB88320), initial and final XOR 0xFFFFFFFF, over chunk type followed by
   chunk data. It does not include the length or stored CRC. `zlib.crc32`
   returns this value when masked with `0xFFFFFFFF`.
4. The original IHDR CRC is `0x{expected_crc:08x}` (`{expected_crc:08x}` as
   four big-endian bytes). The corrupted CRC is `0x{damaged_crc:08x}`. It
   differs by the one-bit mask 0x00000001. The reconstructed CRC is
   `0x{expected_crc:08x}`. Recompute the checksum over `IHDR` + the 13 data
   bytes to restore that value.
5. Reconstruct a copy by restoring the PNG signature, replacing the first
   chunk type with `IHDR`, and writing the computed CRC in big-endian order:

   ```python
   import struct
   import zlib

   data = bytearray(open("archive_07", "rb").read())
   data[0:8] = b"\\x89PNG\\r\\n\\x1a\\n"
   data[12:16] = b"IHDR"
   crc = zlib.crc32(data[12:29]) & 0xFFFFFFFF
   data[29:33] = struct.pack(">I", crc)
   open("recovered.png", "wb").write(data)
   ```

   The build implementation performs these exact transformations in
   `christctf_room2.corrupt`; unrelated bytes are preserved.

6. Expected command results:

   ```text
   $ file recovered.png
   recovered.png: PNG image data, 1120 x 790, 8-bit/color RGB, non-interlaced
   $ pngcheck -v recovered.png
   File: recovered.png ({len(original)} bytes)
{chunk_listing_text}
   No errors detected in recovered.png ({len(expected_chunks)} chunks, ...)
   ```

7. Inspect the map as an image. Start at the triangular survey marker and
   follow the directed transect. Read each anomaly's grid coordinate as row
   then column. The conventional Polybius square above decodes the operator's
   final message to `{flag_suffix}`, completing the flag and contradicting
   the routine-failure account.

## Byte repair map

- Bytes 0–7: `{original[:8].hex(' ')}` → `{damaged[:8].hex(' ')}` (signature).
- Bytes 12–15: `{original[12:16].hex(' ')}` → `{damaged[12:16].hex(' ')}` (IHDR type).
- Bytes 29–32: `{original[29:33].hex(' ')}` → `{damaged[29:33].hex(' ')}` (CRC).
- All other bytes are identical. Reconstructed bytes equal the private original.

## CyberChef workflows

CyberChef official web app: https://gchq.github.io/CyberChef/
The verified operations are From Hex, To Hex, Magic, and CRC Checksum. For
the checksum, choose algorithm CRC-32; its parameters match PNG CRC-32.

1. Header bytes: paste space-separated hex bytes from the hexdump; run From Hex
   (Delimiter Auto), then To Hex (Delimiter Space). The result is a normalized
   byte sequence; compare the signature and ASCII chunk type to the PNG
   structure.
2. File recognition: load the repaired copy as raw input and run Magic. The
   result identifies PNG after its signature is restored.
3. IHDR checksum: enter the candidate four-byte type followed by the 13 IHDR
   data bytes as hex. Run From Hex (Delimiter Auto), then CRC Checksum
   (Algorithm CRC-32). CyberChef returns `{expected_crc:08x}`. Interpret the
   stored checksum as four big-endian bytes and compare.

## Reproducible maintainer build

The private JSON config and private output directory must remain outside the
repository. Install the project and run:

```bash
python -m pip install -e '.[test]'
christctf-room2-build --private-config /secure/path/build-config.json \\
  --private-dir /secure/path/room2-solution
pytest
```

The config contains the flag suffix and route coordinates. The build writes
the original PNG and full answer key only to the external private directory.
The ZIP contains only the five player files. Release manifest and SHA-256
checksums are written under `dist/`.
"""


def _write_private_solution(
    private_dir: Path,
    config_path: Path,
    flag_suffix: str,
    cells: list[tuple[int, int]],
    original: bytes,
    damaged: bytes,
    expected_crc: int,
) -> None:
    private_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    private_dir.chmod(0o700)
    original_path = private_dir / "original.png"
    config_copy_path = private_dir / "build-config.json"
    answer_key_path = private_dir / "answer_key.md"
    original_path.write_bytes(original)
    config_copy_path.write_bytes(config_path.read_bytes())
    answer_key_path.write_text(
        _answer_key(flag_suffix, cells, original, damaged, expected_crc),
        encoding="utf-8",
    )
    for path in (original_path, config_copy_path, answer_key_path):
        path.chmod(0o600)


def _write_archive(root: Path) -> Path:
    archive_path = root / "dist" / ARCHIVE_NAME
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "w") as archive:
        for name in PLAYER_FILES:
            path = root / "challenge" / name
            if not path.is_file():
                raise FileNotFoundError(f"Required player file is missing: {path}")
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
    with zipfile.ZipFile(archive_path) as archive:
        if tuple(sorted(archive.namelist())) != tuple(sorted(PLAYER_FILES)):
            raise RuntimeError("Release ZIP contains unexpected files")
    return archive_path


def build(root: Path, private_config: Path, private_dir: Path) -> Path:
    """Build evidence, external private solution, deterministic ZIP and manifest."""
    root = root.resolve()
    config_path = _external_path(private_config, root, "Private build config")
    private_dir = _external_path(private_dir, root, "Private output directory")
    config = _load_config(config_path, root)
    suffix = config["flag_suffix"]
    cells = config["site_cells"]

    private_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    private_dir.chmod(0o700)
    original_path = private_dir / "original.png"
    render_satellite_image(cells, original_path, config["seed"])
    original = original_path.read_bytes()
    validate_original_image(original, suffix, cells)
    expected_crc = check_source_header(original)

    damaged = corrupt_png(original)
    validate_corruption(original, damaged)
    artifact_path = root / "challenge" / "archive_07"
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_bytes(damaged)

    recovered = reconstruct_png(artifact_path.read_bytes())
    if recovered != original:
        raise RuntimeError("Challenge reconstruction is not byte-identical to the source")
    validate_png(recovered)
    _write_private_solution(
        private_dir, config_path, suffix, cells, original, damaged, expected_crc
    )

    archive_path = _write_archive(root)
    archive_data = archive_path.read_bytes()
    member_records = []
    for name in PLAYER_FILES:
        data = (root / "challenge" / name).read_bytes()
        member_records.append({"path": name, "size": len(data), "sha256": _sha256(data)})
    manifest = {
        "challenge": "CHRISTCTF Room 2: Aster-9 Last Packet",
        "version": "3.0.0",
        "archive": {
            "path": archive_path.name,
            "size": len(archive_data),
            "sha256": _sha256(archive_data),
        },
        "members": member_records,
    }
    dist = root / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    manifest_path = dist / "release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    checksum_path = dist / "SHA256SUMS"
    checksum_path.write_text(
        f"{_sha256(archive_data)}  {archive_path.name}\n"
        f"{_sha256(manifest_path.read_bytes())}  {manifest_path.name}\n",
        encoding="ascii",
    )
    return archive_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the Room 2 player release")
    parser.add_argument(
        "--private-config",
        type=Path,
        default=os.environ.get("CHRISTCTF_PRIVATE_CONFIG"),
        help="external private JSON config (or CHRISTCTF_PRIVATE_CONFIG)",
    )
    parser.add_argument(
        "--private-dir",
        type=Path,
        default=os.environ.get("CHRISTCTF_PRIVATE_DIR"),
        help="external private output directory (or CHRISTCTF_PRIVATE_DIR)",
    )
    parser.add_argument("--root", type=Path, default=REPOSITORY_ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.private_config is None or args.private_dir is None:
        parser.error("provide --private-config and --private-dir outside the public repository")
    try:
        archive = build(args.root, args.private_config, args.private_dir)
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    print(f"Built player package: {archive}")
    print(f"Release manifest: {archive.parent / 'release-manifest.json'}")
    print(f"SHA-256 checksums: {archive.parent / 'SHA256SUMS'}")
    print(f"Private solution artifacts stored outside repository: {args.private_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
