"""End-to-end build controller for the player package and private solution."""

import argparse
import os
from pathlib import Path
import re
import shutil
import sys
import zipfile

from .corrupt import corrupt_png, reconstruct_png
from .image import render_evidence
from .validate import validate_corruption, validate_image

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RELEASE_MEMBERS = ("evidence.bin", "README.txt")
DEFAULT_PRIVATE_FLAG_PATH = REPOSITORY_ROOT / "private" / "flag.txt"


def _read_flag(argument: str | None, root: Path) -> str:
    if argument:
        flag = argument
    elif os.environ.get("CHRISTCTF_FLAG"):
        flag = os.environ["CHRISTCTF_FLAG"]
    else:
        flag_path = root / "private" / "flag.txt"
        if not flag_path.exists():
            raise ValueError(
                "Set CHRISTCTF_FLAG, pass --flag, or create private/flag.txt before building"
            )
        flag = flag_path.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"CHRISTCTF\{[A-Z0-9_]+\}", flag):
        raise ValueError("Flag must match CHRISTCTF{UPPERCASE_LETTERS_DIGITS_OR_UNDERSCORES}")
    return flag


def _write_solution(root: Path, flag: str, original: bytes, damaged: bytes) -> None:
    private = root / "private"
    private.mkdir(parents=True, exist_ok=True)
    (private / "flag.txt").write_text(flag + "\n", encoding="utf-8")
    (private / "original.png").write_bytes(original)
    (private / "answer_key.md").write_text(
        _answer_key(flag, original, damaged),
        encoding="utf-8",
    )


def _answer_key(flag: str, original: bytes, damaged: bytes) -> str:
    ihdr_crc = original[29:33].hex(" ")
    idat_length = int.from_bytes(original[33:37], "big")
    iend_type_offset = len(original) - 8
    return f"""# Private answer key — The Corrupted Evidence

Do not include this file, `flag.txt`, or `original.png` in the player release.

## Flag

`{flag}`

## Official walkthrough

1. Preserve `evidence.bin` and work on a copy. The neutral extension does not
   establish a format; `file evidence.bin` may report generic data because the
   signature has been damaged.
2. Inspect the first bytes with `xxd -g 1 -l 64 evidence.bin`. A PNG begins
   with `89 50 4e 47 0d 0a 1a 0a`; the artifact instead begins with eight
   zero bytes. After the 8-byte signature, bytes 8–11 encode the IHDR payload
   length in big-endian order. The expected first-chunk length is 13.
   The first 16 bytes should look like:

   ```text
   00000000: 00 00 00 00 00 00 00 00 00 00 00 0d 58 58 58 58  ................
   ```

3. A PNG chunk starts at offset 8 with length, then a 4-byte type at offsets
   12–15. The first type is required to be `IHDR`. The artifact has `XXXX`
   there. The IHDR payload and CRC remain in place. Since the CRC covers the
   chunk type and payload, retaining the original CRC is consistent with the
   hypothesis that only the type bytes were altered.
4. Restore the signature and the type on a copy. The exact commands below
   write 8 bytes at offset 0 and 4 bytes at offset 12, leaving all other data
   untouched:

   ```bash
   cp evidence.bin recovered.png
   printf '\\211PNG\\r\\n\\032\\n' | dd of=recovered.png bs=1 seek=0 conv=notrunc status=none
   printf 'IHDR' | dd of=recovered.png bs=1 seek=12 conv=notrunc status=none
   ```

5. Validate independently with `file recovered.png`, `pngcheck -v recovered.png`,
   and an image viewer. `pngcheck` should report three chunks: IHDR (13 bytes),
   IDAT, and IEND, with valid CRCs. The stored IHDR CRC bytes are
   `{ihdr_crc}`; they become valid when the original type is restored. The
   reconstructed file is byte-identical to the private original.

   Expected `file` identification:

   ```text
   recovered.png: PNG image data, 900 x 200, 8-bit/color RGB, non-interlaced
   ```

   The relevant `pngcheck -v` output is:

   ```text
   File: recovered.png ({len(original)} bytes)
     chunk IHDR at offset 0x0000c, length 13
       900 x 200 image, 24-bit RGB, non-interlaced
     chunk IDAT at offset 0x00025, length {idat_length}
     chunk IEND at offset 0x{iend_type_offset:05x}, length 0
   No errors detected in recovered.png (3 chunks, ...)
   ```

6. Read the visible pixels in the recovered image and submit the flag shown
   above. The flag is not stored in PNG text metadata or as raw plaintext in
   the binary.

## Reproducible build

From the repository root, install the package and pass the protected flag:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
CHRISTCTF_FLAG='{flag}' christctf-room2-build
```

This generates `challenge/evidence.bin`, the original in `private/original.png`,
the private flag and this answer key, and `dist/christctf-room2.zip`. The ZIP
contains only `evidence.bin` and `README.txt`.

## Byte-level defects

- Offsets 0–7: original PNG signature `{original[:8].hex(' ')}` changed to
  `{damaged[:8].hex(' ')}`.
- Offsets 12–15: first chunk type `49 48 44 52` (`IHDR`) changed to
  `58 58 58 58` (`XXXX`).
- No other byte changes; notably, the original IHDR CRC `{ihdr_crc}` is kept.
"""


def build(root: Path, flag: str) -> Path:
    """Generate all outputs under root and return the player ZIP path."""
    root = root.resolve()
    challenge = root / "challenge"
    private = root / "private"
    dist = root / "dist"
    original_path = private / "original.png"
    evidence_path = challenge / "evidence.bin"

    render_evidence(flag, original_path)
    original = original_path.read_bytes()
    validate_image(original, flag)

    damaged = corrupt_png(original)
    validate_corruption(original, damaged)
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_bytes(damaged)
    if reconstruct_png(evidence_path.read_bytes()) != original:
        raise RuntimeError("Generated evidence failed reconstruction verification")
    _write_solution(root, flag, original, damaged)

    dist.mkdir(parents=True, exist_ok=True)
    archive_path = dist / "christctf-room2.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in RELEASE_MEMBERS:
            source = challenge / name
            if not source.is_file():
                raise FileNotFoundError(f"Required player-facing file is missing: {source}")
            member = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            member.compress_type = zipfile.ZIP_DEFLATED
            member.external_attr = 0o644 << 16
            archive.writestr(member, source.read_bytes())
    with zipfile.ZipFile(archive_path) as archive:
        if set(archive.namelist()) != set(RELEASE_MEMBERS):
            raise RuntimeError("Release archive contains unexpected files")
    return archive_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the Room 2 challenge and player ZIP")
    parser.add_argument("--flag", help="private flag (or set CHRISTCTF_FLAG)")
    parser.add_argument("--root", type=Path, default=REPOSITORY_ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        flag = _read_flag(args.flag, args.root)
        archive = build(args.root, flag)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    print(f"Built player package: {archive}")
    print(f"Private solution artifacts: {args.root.resolve() / 'private'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
