#!/usr/bin/env python3
"""Check release allowlist, hashes, PNG metadata, and plaintext flag leakage."""

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

from christctf_room2.corrupt import reconstruct_png
from christctf_room2.validate import validate_png

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ARCHIVE = DIST / "christctf-room2.zip"
MANIFEST = DIST / "release-manifest.json"
CHECKSUMS = DIST / "SHA256SUMS"
ALLOWED = {
    "evidence.bin",
    "README.txt",
    "hints/hint1.txt",
    "hints/hint2.txt",
    "hints/hint3.txt",
}
FLAG_PATTERN = re.compile(rb"CHRISTCTF\{[A-Z]{3,25}\}")


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def main() -> int:
    for path in (ARCHIVE, MANIFEST, CHECKSUMS):
        if not path.is_file():
            return _fail(f"Missing release output: {path.relative_to(ROOT)}")

    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return _fail(f"Cannot parse release manifest: {exc}")

    archive_data = ARCHIVE.read_bytes()
    if manifest.get("archive", {}).get("sha256") != sha256(archive_data).hexdigest():
        return _fail("Archive SHA-256 does not match release manifest")
    try:
        checksum_lines = CHECKSUMS.read_text(encoding="ascii").splitlines()
    except OSError as exc:
        return _fail(f"Cannot read checksum file: {exc}")
    expected_hashes = {
        f"dist/{ARCHIVE.name}": sha256(archive_data).hexdigest(),
        f"dist/{MANIFEST.name}": sha256(MANIFEST.read_bytes()).hexdigest(),
    }
    parsed_hashes = {}
    for line in checksum_lines:
        try:
            digest, name = line.split("  ", 1)
        except ValueError:
            return _fail(f"Malformed checksum line: {line!r}")
        parsed_hashes[name] = digest
    if parsed_hashes != expected_hashes:
        return _fail("SHA256SUMS does not match the archive and manifest")

    try:
        with zipfile.ZipFile(ARCHIVE) as archive:
            names = set(archive.namelist())
            if names != ALLOWED:
                return _fail(f"Unexpected archive members: {sorted(names ^ ALLOWED)}")
            members = {name: archive.read(name) for name in sorted(names)}
    except (OSError, zipfile.BadZipFile) as exc:
        return _fail(f"Cannot inspect release archive: {exc}")

    manifest_members = {item["path"]: item for item in manifest.get("members", [])}
    if set(manifest_members) != ALLOWED:
        return _fail("Manifest member list does not match the release allowlist")
    for name, data in members.items():
        record = manifest_members[name]
        if record.get("size") != len(data) or record.get("sha256") != sha256(data).hexdigest():
            return _fail(f"Manifest hash or size mismatch for {name}")
        if FLAG_PATTERN.search(data):
            return _fail(f"Plaintext flag-shaped string appears in {name}")

    try:
        recovered = reconstruct_png(members["evidence.bin"])
        chunks = validate_png(recovered)
        if [kind for kind, _ in chunks][0] != b"IHDR":
            return _fail("Reconstructed evidence has no IHDR")
        if any(kind in {b"tEXt", b"zTXt", b"iTXt"} for kind, _ in chunks):
            return _fail("Reconstructed image contains PNG text metadata")
    except ValueError as exc:
        return _fail(f"Player evidence did not reconstruct as a valid PNG: {exc}")

    tracked = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    ).decode("utf-8", "surrogateescape").split("\0")
    for relative in filter(None, tracked):
        path = ROOT / relative
        if not path.is_file():
            continue
        if FLAG_PATTERN.search(path.read_bytes()):
            return _fail(f"Plaintext flag-shaped string appears in tracked file {relative}")

    print("Release membership, hashes, reconstructed PNG, metadata, and plaintext audit passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
