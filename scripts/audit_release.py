#!/usr/bin/env python3
"""Audit release ZIP membership and check for private-flag plaintext leakage."""

from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "dist" / "christctf-room2.zip"
ALLOWED = {"evidence.bin", "README.txt"}


def main() -> int:
    if not ARCHIVE.is_file():
        print(f"Missing release archive: {ARCHIVE}", file=sys.stderr)
        return 1
    flag_path = ROOT / "private" / "flag.txt"
    if not flag_path.is_file():
        print("Missing private/flag.txt; build the challenge before auditing.", file=sys.stderr)
        return 1
    flag = flag_path.read_bytes().strip()
    with zipfile.ZipFile(ARCHIVE) as archive:
        names = set(archive.namelist())
        if names != ALLOWED:
            print(f"Unexpected ZIP members: {sorted(names ^ ALLOWED)}", file=sys.stderr)
            return 1
        leaks = []
        for name in sorted(names):
            data = archive.read(name)
            if flag in data:
                leaks.append(name)
    if leaks:
        for name in leaks:
            print(f"Configured flag appears as plaintext in {name}.", file=sys.stderr)
        return 1
    print("Release membership and configured-flag plaintext audit passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
