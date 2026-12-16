CHRISTCTF ROOM 2: THE CORRUPTED EVIDENCE
Category: Digital Forensics
Difficulty: Intermediate | Suggested time: 30–60 minutes

CASE BACKGROUND
An unidentified binary recovered from an archived satellite-survey dataset
appears damaged. Preserve the supplied evidence and determine whether its
structure can be repaired without changing unrelated bytes. The recovered
image may contain more than geographic detail.

INVESTIGATION OBJECTIVES
1. Identify the file format from its contents rather than its filename.
2. Examine its structure and account for integrity-check failures.
3. Make and document the minimum justified repairs on a copy.
4. Validate the recovered image, then interpret its survey features.

AVAILABLE TOOLS
Use file, xxd, strings, pngcheck, a hex editor, Python, CyberChef, or equivalent
tools. No paid software or internet connection is required. CyberChef is
optional; command-line and offline workflows are documented in the project
materials.

CYBERCHEF WORKFLOWS
Official app: https://gchq.github.io/CyberChef/
The supported operations below are From Hex, To Hex, Magic, and CRC Checksum.
CyberChef is optional; the same work can be done with xxd, Python, and pngcheck.

1. Hex and ASCII: input space-separated byte pairs copied from your own hex
   inspection. Run From Hex (Delimiter: Auto), then To Hex (Delimiter: Space).
   The normalized bytes should match your input; use them to reason about
   readable chunk types and binary fields.
2. Format identification: load your repaired copy as raw file input and run
   Magic. It should recognize PNG after the signature is valid.
3. Checksum: input the candidate chunk type followed by its data as hex. Run
   From Hex (Delimiter: Auto), then CRC Checksum (Algorithm: CRC-32). The
   operation returns an eight-digit hexadecimal value. Compare it with the
   stored checksum interpreted as a big-endian number.

SUBMISSION
Submit the recovered flag in the format CHRISTCTF{...}.

EVIDENCE HANDLING
Keep evidence.bin unchanged and work on a copy. Record the original hash,
document every proposed change, and validate the recovered file before
interpreting the imagery.

TIERED HINTS
Hints are included in hints/hint1.txt, hints/hint2.txt, and hints/hint3.txt.
Open them in order; each reveals more about the investigation.
