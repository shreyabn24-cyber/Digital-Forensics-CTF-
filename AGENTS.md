# Contributor guide

- Keep player-facing content in `challenge/`; keep generated originals and the answer key in ignored `private/`.
- Never add the flag, original image, or answer key to tracked files or the release archive.
- Build through `christctf-room2-build` and test with `pytest`.
- Preserve the baseline design: zero all eight signature bytes and replace only the four IHDR type bytes with `XXXX`; do not change the stored IHDR CRC.
- Keep evidence generation deterministic and verify all PNG chunk CRCs before packaging.
- Update player documentation only with information that does not disclose the corruption locations or repair bytes.
