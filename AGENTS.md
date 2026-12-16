# Contributor guide

- Keep player-facing content in `challenge/`; keep private configuration, generated originals, the flag, and answer key outside the public repository.
- Never add the flag, original image, private configuration, or answer key to tracked files or the release archive. `.gitignore` is not a security boundary.
- Build through `christctf-room2-build` and test with `pytest`.
- Preserve the defined corruption design: zero the eight signature bytes, replace the four IHDR type bytes with `XXXX`, and flip exactly one bit in the stored IHDR CRC; restore the CRC calculated over type plus data.
- Keep evidence generation deterministic and verify all PNG chunk CRCs before packaging.
- Update player documentation only with information that does not disclose the corruption locations or repair bytes.
