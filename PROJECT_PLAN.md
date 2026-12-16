# Room 2 upgrade: implementation and acceptance record

## Design

This upgrade retains the unknown binary and PNG reconstruction concept while adding a CRC32 repair and a single satellite-map clue. The flag is derived from a directed sequence of grid coordinates decoded with a conventional Polybius square. No country or real-world location is required.

## Components

| Area | Purpose |
| --- | --- |
| `src/christctf_room2/image.py` | Deterministic fictional terrain, map grid, and route anomalies |
| `src/christctf_room2/corrupt.py` | PNG CRC32 calculation, three controlled defects, reconstruction |
| `src/christctf_room2/validate.py` | Chunk, checksum, image, and visual clue validation |
| `src/christctf_room2/build.py` | External private config/output, player archive, manifest, and SHA-256 |
| `challenge/` | Player brief, evidence, and tiered hints only |
| `docs/` | Architecture, forensics, CyberChef, Kali, cross-platform, and release guidance |
| `tests/` | Synthetic-code tests for exact byte changes, reproducibility, reconstruction, and separation |

## Security boundary

The current upgrade's config, original image, active flag, and answer key live outside this checkout; the builder enforces that boundary. The release archive is an explicit allowlist; ignore patterns are not considered access control. An earlier public draft revision included the first-generation banner evidence and a synthetic test flag. This upgrade replaces the active artifact and rotates the solution, but does not erase published Git/PR history; see `docs/release.md` before using this repository for a live event.

## Acceptance

The build validates the source PNG, applies only the 8 signature, 4 IHDR-type, and 4 IHDR-CRC byte changes, reconstructs the source exactly, checks every chunk CRC and visual site, and packages only five player files. Tests use an unrelated synthetic route and flag suffix.

The manual cold-player check uses only the ZIP, local file/hex/PNG tools, and image viewer; CyberChef is documented as optional.
