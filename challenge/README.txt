ASTER-9 | INCIDENT 7
CHRISTCTF ROOM 2 — DIGITAL FORENSICS

INCIDENT REPORT

At 03:17 UTC, the Aster-9 satellite-monitoring station stopped transmitting
during an outbound survey transfer. The signed shutdown report attributes
the loss to an automatic thermal interlock. A receiver log, however, records
the transfer's final packet several minutes after the report's stated
shutdown time. No telemetry survives to explain the discrepancy.

An incomplete archive recovered from the station contains one unidentified
data object. Your team has been asked to determine whether it can be
reconstructed without altering unrelated data, then establish what the
survey can tell us about Aster-9's final transmission.

INVESTIGATION

Preserve the supplied object and record its hash before analysis. Identify
its format from its contents, examine its structure, and document the
minimum justified repairs on a working copy. Validate the reconstructed
image before interpreting the survey markings. Decide whether the official
account fits the recovered record.

AVAILABLE TOOLS

Use standard forensic tools such as file, xxd, strings, pngcheck, a hex
editor, Python, or CyberChef. No paid software or internet connection is
required. The hints are progressive; consult them in order if you need a
nudge.

SUBMISSION

Submit the recovered message in the format CHRISTCTF{...} to the challenge
service provided by your event organizer.

EVIDENCE HANDLING

Keep archive_07 unchanged. Record its original hash, work on a copy, and
validate the reconstructed image before drawing conclusions. The survey
markings are part of the recovered record; do not assume the shutdown
report is complete.
