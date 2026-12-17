# Architecture and challenge design

## Components

- `image.py` creates a deterministic, fictional Aster-9 overhead survey map with Pillow. A bounded private configuration supplies the ordered marked grid cells; no text flag is drawn or placed in PNG metadata.
- `corrupt.py` validates the source IHDR, calculates PNG CRC-32, applies the three intended header changes, and reconstructs the image for build-time verification.
- `validate.py` parses all PNG chunks, checks their CRCs, verifies image decode/dimensions, checks route pixels, and enforces the private suffix-to-route invariant.
- `build.py` reads private configuration and writes original/solution output only to paths outside the repository. It creates a strict allowlist ZIP, release manifest, and SHA-256 file.
- `challenge/` is the player package source: incident briefing, three tiered hints, and the neutral-named `archive_07`.
- `tests/` uses a synthetic test route and checks determinism, exact byte changes, checksum reconstruction, visual coordinates, package contents, and private path boundaries.
- `scripts/audit_release.py` checks the final ZIP allowlist, hashes, and plaintext flag-pattern leakage.
- `api.py` exposes health, safe challenge metadata, allowlisted package download, and flag-submission endpoints. The canonical flag is read from a private environment variable, compared without returning it, and can be accessed by an independently developed frontend.

## Single visual clue mechanism

The map has a labeled 5×5 grid. A sequence of identical survey anomalies is connected by a directed transect, with a unique start marker and a marked endpoint. Read each cell as (row, column), in transect order, and use the conventional Polybius square with I/J sharing a cell. The resulting letters are the operator's final message and the flag suffix. The incident briefing supplies the discrepancy that makes the route worth investigating; no external geographic facts are needed.

The actual route and flag suffix live in an external private config, never in the public source tree. Public code contains only the general map renderer and validation logic. The challenge artifact itself encodes the clue visually, which is the intended investigation; progressive hints support the route interpretation without stating its answer.

## PNG and CRC design

A PNG begins with an 8-byte signature. Each chunk has a 4-byte big-endian data length, 4-byte type, payload, and 4-byte CRC. IHDR has a 13-byte payload. The CRC is computed over the chunk type followed by its payload; it excludes the length and stored CRC.

The build applies exactly three defects: zeroes the signature, replaces the IHDR type with `XXXX`, and flips one low-order bit in the stored IHDR CRC. All other bytes—including dimensions, color mode, and IDAT image data—are preserved. Reconstruction derives the CRC using standard PNG CRC-32 (CRC-32/ISO-HDLC) and writes it big-endian.

## Private-data boundary

The maintainer config, original image, full flag, and answer key must be stored outside the public repository. Build code rejects private config or output paths inside the repository. The archive is assembled from a hard-coded five-file allowlist; it never packages source, private output, or the manifest. The submission API reads the canonical flag only from `CHRISTCTF_FLAG`; its responses contain only validation status. Git ignore rules are defense in depth only.

## Determinism

The terrain uses a fixed random seed from the private config and fixed geometry. ZIP member order, timestamps, permissions, and compression are fixed. Repeated builds with the same Python/Pillow/zlib stack and config produce byte-identical artifacts and release files.
