# Architecture and component guide

The project separates reproducible source from generated evidence and release output:

- `src/christctf_room2/image.py` draws the original evidence with Pillow using an embedded 5×7 pixel alphabet. The flag is rendered as image pixels; no system font or external image is needed.
- `src/christctf_room2/corrupt.py` validates the source PNG, applies the two defined modifications, and implements the exact inverse operation for build verification.
- `src/christctf_room2/validate.py` checks the PNG signature, chunk sequence and CRCs, image decode, visual flag glyphs, and leakage invariants.
- `src/christctf_room2/build.py` runs the full pipeline, writes private solution materials, and creates an allowlisted ZIP.
- `builder/build.py` is a small repository-local entry point. The installed `christctf-room2-build` command is the recommended single build command.
- `challenge/` contains the participant brief and generated evidence only. `dist/christctf-room2.zip` includes only those two files.
- `private/` contains the original PNG, flag configuration, and official walkthrough. It is ignored by Git and never included in the release.
- `tests/` covers low-level transformations and full build/release behavior. `scripts/audit_release.py` independently checks release membership and plaintext flag leakage.

## Artifact layout

A PNG begins with an 8-byte signature. Each chunk has a 4-byte big-endian data length, 4-byte type, payload, and CRC-32 over the type plus payload. IHDR is the first chunk and has a 13-byte payload. The baseline corruption changes only the signature and the four bytes of the first chunk type; the original IHDR CRC is deliberately retained. Restoring those bytes revalidates that CRC.

The image is RGB, 900 × 200 pixels. A small project-owned bitmap font makes output independent of host-installed fonts. Pillow encodes the image without ancillary text chunks or metadata.

## Determinism

Generation uses fixed drawing coordinates and colors, a fixed bitmap alphabet, and explicit PNG encoding options. Repeated builds with the same Python/Pillow/zlib stack and flag produce byte-identical output. Different Pillow/zlib versions may vary in compressed IDAT encoding while preserving image content and challenge semantics.
