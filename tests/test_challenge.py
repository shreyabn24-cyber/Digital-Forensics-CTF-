from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

import pytest
from PIL import Image

from christctf_room2.build import PLAYER_FILES, build
from christctf_room2.corrupt import (
    CORRUPTED_IHDR_TYPE,
    CORRUPTED_SIGNATURE,
    CRC_DAMAGE_MASK,
    IHDR_CRC_OFFSET,
    IHDR_TYPE_OFFSET,
    PNG_SIGNATURE,
    check_source_header,
    corrupt_png,
    png_crc32,
    reconstruct_png,
)
from christctf_room2.image import CANVAS_SIZE, decode_route, render_satellite_image
from christctf_room2.validate import (
    validate_corruption,
    validate_original_image,
    validate_png,
)

TEST_SUFFIX = "CODE"
TEST_CELLS = [(1, 3), (3, 4), (1, 4), (1, 5)]
TEST_SEED = 6841


def create_config(tmp_path: Path, suffix: str = TEST_SUFFIX, cells=None) -> tuple[Path, Path, Path]:
    project = tmp_path / "public-project"
    project.mkdir()
    (project / "challenge" / "hints").mkdir(parents=True)
    for relative in PLAYER_FILES:
        source = Path(__file__).parents[1] / "challenge" / relative
        destination = project / "challenge" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())

    private = tmp_path / "private-material"
    private.mkdir()
    route = cells if cells is not None else TEST_CELLS
    config = private / "build-config.json"
    config.write_text(
        json.dumps(
            {
                "flag_suffix": suffix,
                "site_cells": [list(cell) for cell in route],
                "seed": TEST_SEED,
            }
        ),
        encoding="utf-8",
    )
    return project, config, private / "solution"


def generated_png(tmp_path: Path, cells=TEST_CELLS) -> bytes:
    path = tmp_path / "source.png"
    render_satellite_image(cells, path, TEST_SEED)
    return path.read_bytes()


def test_satellite_image_is_deterministic_and_contains_only_visual_clue(tmp_path: Path) -> None:
    first = tmp_path / "first.png"
    second = tmp_path / "second.png"
    render_satellite_image(TEST_CELLS, first, TEST_SEED)
    render_satellite_image(TEST_CELLS, second, TEST_SEED)
    assert first.read_bytes() == second.read_bytes()
    assert decode_route(TEST_CELLS) == TEST_SUFFIX
    validate_original_image(first.read_bytes(), TEST_SUFFIX, TEST_CELLS)

    with Image.open(first) as image:
        assert image.size == CANVAS_SIZE
        assert image.mode == "RGB"
        assert image.info == {}
    assert b"CHRISTCTF{" not in first.read_bytes()
    assert TEST_SUFFIX.encode() not in first.read_bytes()


def test_png_chunks_and_crc_are_valid_before_corruption(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    assert original.startswith(PNG_SIGNATURE)
    chunk_types = [kind for kind, _ in validate_png(original)]
    assert chunk_types[0] == b"IHDR"
    assert chunk_types[-1] == b"IEND"
    assert all(kind == b"IDAT" for kind in chunk_types[1:-1])
    assert check_source_header(original) == png_crc32(b"IHDR", original[16:29])


def test_crc32_uses_standard_png_reflected_convention() -> None:
    assert png_crc32(b"1234", b"56789") == 0xCBF43926


def test_three_corruptions_change_only_signature_type_and_crc(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    damaged = corrupt_png(original)
    validate_corruption(original, damaged)

    assert damaged[:8] == CORRUPTED_SIGNATURE
    assert damaged[12:16] == CORRUPTED_IHDR_TYPE
    original_crc = int.from_bytes(original[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4], "big")
    damaged_crc = int.from_bytes(damaged[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4], "big")
    assert damaged_crc == original_crc ^ CRC_DAMAGE_MASK
    changed = {i for i, pair in enumerate(zip(original, damaged)) if pair[0] != pair[1]}
    assert changed == set(range(8)) | set(range(12, 16)) | {32}
    assert len(changed) == 13


def test_crc32_reconstruction_restores_png_and_pixels(tmp_path: Path) -> None:
    original = generated_png(tmp_path)
    damaged = corrupt_png(original)
    recovered = reconstruct_png(damaged)
    assert recovered == original
    assert validate_png(recovered)[0] == (b"IHDR", 13)
    validate_original_image(recovered, TEST_SUFFIX, TEST_CELLS)


def test_reconstruction_rejects_unexpected_signature_or_chunk_type() -> None:
    with pytest.raises(ValueError, match="signature"):
        reconstruct_png(b"badbytes" + b"\x00\x00\x00\rXXXX" + b"\x00" * 21)
    with pytest.raises(ValueError, match="IHDR type"):
        reconstruct_png(CORRUPTED_SIGNATURE + b"\x00\x00\x00\rABCD" + b"\x00" * 21)


def test_route_validation_rejects_wrong_private_code(tmp_path: Path) -> None:
    project, config_path, private_dir = create_config(
        tmp_path, suffix="OTHER", cells=TEST_CELLS
    )
    with pytest.raises(ValueError, match="does not decode"):
        build(project, config_path, private_dir)


def test_build_separates_private_files_and_creates_verified_release(tmp_path: Path) -> None:
    project, config_path, private_dir = create_config(tmp_path)
    first_archive = build(project, config_path, private_dir)
    first_hash = sha256(first_archive.read_bytes()).hexdigest()
    first_original = (private_dir / "original.png").read_bytes()
    second_archive = build(project, config_path, private_dir)

    assert second_archive.read_bytes() == first_archive.read_bytes()
    assert sha256(second_archive.read_bytes()).hexdigest() == first_hash
    assert (private_dir / "original.png").read_bytes() == first_original
    assert (private_dir / "answer_key.md").is_file()
    assert (private_dir / "build-config.json").is_file()
    assert (private_dir / "answer_key.md").is_relative_to(tmp_path)
    original_crc = check_source_header(first_original)
    damaged_crc = int.from_bytes(
        (project / "challenge" / "archive_07").read_bytes()[IHDR_CRC_OFFSET:IHDR_CRC_OFFSET + 4],
        "big",
    )
    private_solution = (private_dir / "answer_key.md").read_text(encoding="utf-8")
    assert f"CHRISTCTF{{{TEST_SUFFIX}}}" in private_solution
    assert f"0x{original_crc:08x}" in private_solution
    assert f"0x{damaged_crc:08x}" in private_solution

    with zipfile.ZipFile(first_archive) as package:
        assert set(package.namelist()) == set(PLAYER_FILES)
        contents = {name: package.read(name) for name in package.namelist()}
    complete_test_flag = f"CHRISTCTF{{{TEST_SUFFIX}}}".encode()
    assert all(complete_test_flag not in data for data in contents.values())
    assert b"CHRISTCTF{" not in contents["archive_07"]
    assert TEST_SUFFIX.encode() not in contents["archive_07"]
    assert "archive_07" in contents
    assert not any(name.lower() in {"bin", "evidence", "challenge_files", "corrupted_files", "solutions"} for name in contents)
    assert all("original" not in name.lower() and "solution" not in name.lower() for name in contents)
    assert all("private" not in name.lower() for name in contents)
    assert not (project / "private").exists()

    manifest_path = project / "dist" / "release-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["archive"]["sha256"] == first_hash
    checksums = (project / "dist" / "SHA256SUMS").read_text(encoding="ascii")
    assert re.search(rf"^{first_hash}  christctf-room2\.zip$", checksums, re.M)
    assert sha256(manifest_path.read_bytes()).hexdigest() in checksums


def test_private_inputs_and_outputs_are_rejected_inside_public_repository(tmp_path: Path) -> None:
    project, config_path, private_dir = create_config(tmp_path)
    inside_config = project / "local-config.json"
    inside_config.write_text(config_path.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValueError, match="outside the public repository"):
        build(project, inside_config, private_dir)
    with pytest.raises(ValueError, match="outside the public repository"):
        build(project, config_path, project / "private")
