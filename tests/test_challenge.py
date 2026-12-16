from pathlib import Path
import struct
import zipfile

import pytest
from PIL import Image

from christctf_room2.build import build
from christctf_room2.corrupt import (
    CORRUPTED_IHDR_TYPE,
    CORRUPTED_SIGNATURE,
    IHDR_CRC_OFFSET,
    IHDR_TYPE_OFFSET,
    PNG_SIGNATURE,
    corrupt_png,
    reconstruct_png,
)
from christctf_room2.image import render_evidence
from christctf_room2.validate import validate_corruption, validate_image, validate_png

FLAG = "CHRISTCTF{PIXEL_FLAG_TEST}"


def generated_png(tmp_path: Path, flag: str = FLAG) -> bytes:
    path = tmp_path / "source.png"
    render_evidence(flag, path)
    return path.read_bytes()


def test_original_png_generation_signature_structure_and_pixels(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    assert original.startswith(PNG_SIGNATURE)
    assert validate_png(original) == [(b"IHDR", 13), (b"IDAT", len(original) - 57), (b"IEND", 0)]
    validate_image(original, FLAG)
    with Image.open(tmp_path / "source.png") as image:
        assert image.size == (900, 200)
        assert image.info == {}


def test_corruption_changes_exactly_twelve_intended_bytes(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    damaged = corrupt_png(original)
    validate_corruption(original, damaged)

    assert damaged[:8] == CORRUPTED_SIGNATURE
    assert damaged[8:12] == original[8:12]
    assert damaged[12:16] == CORRUPTED_IHDR_TYPE
    assert damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4] == original[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4]
    differing = [i for i, (before, after) in enumerate(zip(original, damaged)) if before != after]
    assert differing == list(range(8)) + list(range(IHDR_TYPE_OFFSET, IHDR_TYPE_OFFSET + 4))
    assert len(differing) == 12


def test_reconstruction_is_byte_exact_and_valid(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    damaged = corrupt_png(original)
    recovered = reconstruct_png(damaged)
    assert recovered == original
    validate_image(recovered, FLAG)


def test_detection_rejects_wrong_signature_and_ihdr() -> None:
    with pytest.raises(ValueError, match="signature"):
        reconstruct_png(b"badbytes" + b"\x00\x00\x00\rXXXX" + b"\x00" * 17)
    with pytest.raises(ValueError, match="IHDR type"):
        reconstruct_png(CORRUPTED_SIGNATURE + b"\x00\x00\x00\rABCD" + b"\x00" * 17)


def test_source_png_crc_is_valid_after_type_recovery(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    damaged = corrupt_png(original)
    assert damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4] == original[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4]
    assert struct.unpack(">I", original[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4])[0] > 0
    assert validate_png(reconstruct_png(damaged))[0] == (b"IHDR", 13)


def test_build_is_reproducible_and_keeps_private_files_out_of_release(tmp_path: Path) -> None:
    root = tmp_path / "project"
    (root / "challenge").mkdir(parents=True)
    brief = Path(__file__).parents[1] / "challenge" / "README.txt"
    (root / "challenge" / "README.txt").write_bytes(brief.read_bytes())

    first_zip = build(root, FLAG)
    first_evidence = (root / "challenge" / "evidence.bin").read_bytes()
    first_original = (root / "private" / "original.png").read_bytes()
    second_zip = build(root, FLAG)
    assert (root / "challenge" / "evidence.bin").read_bytes() == first_evidence
    assert (root / "private" / "original.png").read_bytes() == first_original
    assert first_zip.read_bytes() == second_zip.read_bytes()

    with zipfile.ZipFile(first_zip) as archive:
        assert set(archive.namelist()) == {"README.txt", "evidence.bin"}
        assert FLAG.encode() not in archive.read("README.txt")
        assert FLAG.encode() not in archive.read("evidence.bin")
        for member in archive.namelist():
            assert "private" not in member
            assert "answer" not in member.lower()
            assert "original" not in member.lower()
    assert (root / "private" / "flag.txt").read_text().strip() == FLAG
    assert (root / "private" / "answer_key.md").is_file()
    assert first_original.startswith(PNG_SIGNATURE)


def test_player_files_have_no_plaintext_flag_strings(tmp_path: Path) -> None:
    root = tmp_path / "project"
    (root / "challenge").mkdir(parents=True)
    (root / "challenge" / "README.txt").write_bytes(
        (Path(__file__).parents[1] / "challenge" / "README.txt").read_bytes()
    )
    archive = build(root, FLAG)
    with zipfile.ZipFile(archive) as package:
        for name in package.namelist():
            assert FLAG.encode() not in package.read(name)
