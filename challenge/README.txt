CHRISTCTF ROOM 2: THE CORRUPTED EVIDENCE
Category: Digital Forensics
Difficulty: Intermediate to Advanced

CASE BRIEF
An evidence export arrived without a trustworthy filename or file-type
extension. The artifact has been retained as evidence.bin. Your task is to
identify what it contains, determine whether its structure is intact, and
recover the evidence without changing unrelated bytes.

INVESTIGATION OBJECTIVES
1. Identify the underlying file format from the bytes, not the filename.
2. Examine its structure and locate the defect or defects.
3. Repair the artifact with the smallest justified byte changes.
4. Validate the recovered evidence and read the flag shown in it.

SUBMISSION
Submit the visible flag in the format CHRISTCTF{...}.

PROVIDED FILE
evidence.bin — the sole evidence artifact for this investigation.

TIERED HINTS
Hint 1: A familiar file can still be recognizable after its extension is
removed. Compare its opening bytes with known file signatures.
Hint 2: If the signature suggests a container, inspect its chunks in order.
The first chunk describes how the rest of the image should be interpreted.
Hint 3: Chunk types, lengths, and CRCs provide independent ways to test a
careful repair. Make only changes supported by the structure.

Use your preferred hex editor or standard forensic utilities. Do not rely on
the filename as proof of format. Keep an untouched copy of the supplied file
and document each byte-level change you make.
