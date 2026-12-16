# Project plan and completion record

## Scope

Deliver a self-contained Room 2 digital forensics challenge in which players identify an unknown binary artifact as a damaged PNG, reason about its chunk layout, restore it, validate the result, and submit the flag visible in the image.

## Components

| Area | Purpose |
| --- | --- |
| `src/christctf_room2/` | Deterministic image generation, controlled corruption, reconstruction, validation, and build orchestration |
| `builder/` | Human-friendly build entry point |
| `challenge/` | Only player-facing files: the corrupted artifact and neutral challenge brief |
| `private/` | Ignored generated original, flag configuration, and official solution |
| `tests/` | Unit and integration coverage for bytes, image, package, and leakage invariants |
| `scripts/` | Release/package audit helpers |
| `docs/` | Architecture, build, forensic-method, and Kali guidance |
| `.github/` | Continuous integration test workflow |

## Build and acceptance checks

The one-command build generates a deterministic 900 × 200 PNG from a configured flag, validates it, corrupts precisely the signature and IHDR type, verifies that restoring those bytes recreates the original, writes private solution material, and creates a ZIP allowlisted to the two player files.

Acceptance tests check PNG structure and CRCs, exact changed-byte offsets, byte preservation, valid reconstruction, pixel-level flag rendering, repeatability, archive contents, metadata/strings leakage, and separation of private files from the player package.

## Difficulty decisions

The baseline has exactly two defects and no undocumented values. Participants can infer PNG structure from the file signature/chunk specification, verify the IHDR CRC, and independently validate the repair. Additional corruption and side-channel mechanics are intentionally excluded; they would undermine the concise, reproducible solve path.

## Completion

The source, player brief, build pipeline, tests, and technical documentation are maintained together. Generated private artifacts and the release ZIP are local build outputs and are excluded from version control.
