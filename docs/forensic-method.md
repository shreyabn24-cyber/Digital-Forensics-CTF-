# Forensic investigation guide

This guide covers useful methods, not the challenge's specific defects or their repair values.

## Preserve and identify

Work on a copy and record its hash before modifying it:

```bash
cp evidence.bin working.bin
sha256sum evidence.bin working.bin
file evidence.bin
xxd -g 1 -l 64 evidence.bin
strings -a evidence.bin
```

`file` and a hex view can reveal a familiar signature even when the extension is misleading. `strings` is a triage aid, not a reliable image or binary-structure validator.

## Examine structure

For PNG, review the signature and chunk sequence. A chunk comprises a 4-byte length, 4-byte type, payload of that length, and 4-byte CRC. The first chunk is IHDR. Use `xxd` or a hex editor to reason about offsets and compare bytes; avoid broad search-and-replace operations.

If installed, `pngcheck -v working.bin` can report signature, chunk, and CRC problems. A parser error can be caused by an earlier damaged structure, so reason from the bytes and validate incrementally rather than assuming every reported downstream error is an independent defect.

## Repair and validate

Record each proposed change and its rationale. Restore only bytes justified by the format and evidence. Then run `file`, `pngcheck -v`, and an image viewer or decoder on the repaired copy. Verify that all chunks and CRCs validate and that the recovered image is readable. Compare the repaired bytes with the original evidence to ensure only intended offsets changed.

Hex editors such as GHex, Bless, or `hexedit` can edit a copy in place. `xxd -r` can also reconstruct binary data from a carefully reviewed hex dump. Keep the pristine `evidence.bin` unchanged.
