# Forensic investigation method

Work on a copy and record the supplied artifact's hash:

```bash
cp archive_07 working_copy
sha256sum archive_07 working_copy
file archive_07
xxd -g 1 -l 64 archive_07
strings -a archive_07
```

`file` and a hex view can reveal a familiar format even if the filename is misleading. `strings` is only a triage aid; it cannot establish a binary file's structure or reveal a pixel-encoded visual clue.

For PNG, examine the signature and chunk sequence. A chunk comprises a 4-byte length, 4-byte type, payload, and 4-byte CRC. The first chunk describes image dimensions and encoding. PNG CRC-32 covers the chunk type and payload. Compare the stored checksum against a checksum calculated over those exact bytes.

Use `pngcheck -v` to inspect chunk structure and CRC errors after making a proposed repair. A first-chunk failure can cause downstream parser errors, so do not treat every reported error as an independent defect. Preserve the pristine evidence and document the rationale and offsets for every change.

After recovery, decode the image and inspect it visually. Use the map grid and the directed survey route; the player hints describe how to interpret the route without revealing its message. Compare the recovered message with the incident briefing's shutdown timeline before concluding whether the report is consistent.

Hex editors such as HxD, GHex, Bless, or `hexedit` can edit a copy. CyberChef can normalize hexadecimal input and calculate CRC-32; see [the verified CyberChef workflows](cyberchef.md). Internet access is not required: Python and local command-line tools provide a complete alternative.
