# Aster-9: implementation and acceptance record

## Design

The investigation begins with Aster-9's unexplained shutdown and an incomplete recovered archive. Players identify the unknown file, reconstruct its PNG structure, verify the image, then decode the directed satellite-survey route as the station's final message. The flag is derived from the route's grid coordinates using the supplied conventional Polybius square; no country or real-world location is required.

## Components

| Area | Purpose |
| --- | --- |
| `src/christctf_room2/image.py` | Deterministic fictional terrain, map grid, and route anomalies |
| `src/christctf_room2/corrupt.py` | PNG CRC32 calculation, three controlled defects, reconstruction |
| `src/christctf_room2/validate.py` | Chunk, checksum, image, and visual clue validation |
| `src/christctf_room2/build.py` | External private config/output, player archive, manifest, and SHA-256 |
| `challenge/` | Aster-9 incident brief, neutral-named `archive_07`, and tiered hints only |
| `docs/` | Architecture, forensics, CyberChef, Kali, cross-platform, and release guidance |
| `tests/` | Synthetic-code tests for exact byte changes, reproducibility, reconstruction, and separation |
| `src/christctf_room2/api.py` | Frontend-independent health, metadata, package-download, and submission API |

## Security boundary

The canonical flag, private build config, original image, and answer key must be provisioned outside this checkout. No event flag is committed; the backend fails closed unless the maintainer supplies `CHRISTCTF_FLAG` through a protected environment. The release archive is an explicit allowlist; ignore patterns are not considered access control. An earlier public draft revision included the first-generation banner evidence and a synthetic test flag. This upgrade replaces the active artifact, but does not erase published Git/PR history; see `docs/release.md` before using this repository for a live event.

## Acceptance

The build validates the source PNG, applies only the 8 signature, 4 IHDR-type, and 4 IHDR-CRC byte changes, reconstructs the source exactly, checks every chunk CRC and visual site, and packages only five player files. Tests use an unrelated synthetic route and flag suffix. API checks cover health, public metadata, ZIP allowlisting, and correct/incorrect submissions without returning the flag.

The manual cold-player check uses the downloaded ZIP, local file/hex/PNG tools, and image viewer; CyberChef is documented as optional. Backend downloads use `GET /api/package`; submissions use `POST /api/submit`.
