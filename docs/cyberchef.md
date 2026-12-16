# CyberChef investigation workflows

CyberChef is optional. The documented operations were checked against the official CyberChef default branch (`master`) on 2026-12-16: **From Hex**, **To Hex**, **Magic**, and **CRC Checksum** are present; CRC Checksum includes **CRC-32** and **CRC-32/ISO-HDLC**. The official application is at [gchq.github.io/CyberChef](https://gchq.github.io/CyberChef/). Operation source: [FromHex](https://github.com/gchq/CyberChef/blob/master/src/core/operations/FromHex.mjs), [ToHex](https://github.com/gchq/CyberChef/blob/master/src/core/operations/ToHex.mjs), [Magic](https://github.com/gchq/CyberChef/blob/master/src/core/operations/Magic.mjs), [CRCChecksum](https://github.com/gchq/CyberChef/blob/master/src/core/operations/CRCChecksum.mjs).

CyberChef can be run from a locally saved distribution when internet access is unavailable. It is not required: all stages can be completed with `xxd`, a hex editor, Python's `zlib.crc32`, and an image viewer.

## Workflow 1: hexadecimal and byte representation

- **Input:** Copy byte pairs from a selected `xxd -g 1` excerpt. Remove the offset column and ASCII gutter; keep only the hexadecimal bytes.
- **Operations, in order:** `From Hex` (Delimiter: Auto) → `To Hex` (Delimiter: Space).
- **Expected output:** The same bytes as normalized, space-separated hexadecimal. Compare this with the original dump and inspect printable ASCII separately.
- **Learn:** Hexadecimal text is only a representation of bytes; a four-byte chunk type can be checked both as hex and ASCII.

## Workflow 2: file-type recognition

- **Input:** Load the repaired working copy as raw file input.
- **Operations, in order:** `Magic`.
- **Expected output:** A detection result identifying PNG based on its signature.
- **Learn:** File identification depends on content, and repairing a valid signature lets a signature-based detector classify the file.

## Workflow 3: IHDR CRC-32

- **Input:** Enter the candidate four-byte IHDR type followed directly by its 13 data bytes as hex pairs. Do not include the length or stored CRC.
- **Operations, in order:** `From Hex` (Delimiter: Auto) → `CRC Checksum` (Algorithm: CRC-32; CRC-32/ISO-HDLC is equivalent).
- **Expected output:** An eight-character lowercase hexadecimal checksum. Compare it to the four stored bytes interpreted as one big-endian 32-bit number.
- **Learn:** PNG computes CRC over type then data. The length and stored CRC bytes are not inputs to this checksum.

CyberChef's CRC Checksum operation returns the checksum as a hex string. Its CRC-32 parameters use polynomial `0x04C11DB7`, initial value `0xFFFFFFFF`, reflected input/output, and final XOR `0xFFFFFFFF`, matching PNG's CRC convention.
