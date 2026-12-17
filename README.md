<div align="center">

# ASTER-9: THE LAST PACKET

### A digital forensics investigation into a station that went quiet.

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Category: Digital Forensics](https://img.shields.io/badge/Category-Digital%20Forensics-263746)
![Difficulty: Intermediate](https://img.shields.io/badge/Difficulty-Intermediate-386B57)
<img src="docs/images/survey-hero.svg" alt="Illustrative dark satellite-survey map with terrain, a river, roads, and survey grid. This is project artwork, not the challenge evidence." width="100%">

**CHRISTCTF · Room 2 · Student-developed CTF project**

</div>

---

## Project overview

**Aster-9: The Last Packet** is a portable digital forensics challenge built around an unidentified object recovered after a fictional satellite-monitoring station abruptly stopped transmitting. The official report blames a routine thermal shutdown, but a receiver record timestamps the final incomplete transfer after the reported shutdown. Investigators must reconstruct the survey archive and decide whether the official account fits the evidence.

The challenge is designed as a structured investigation rather than a flag-in-a-file exercise. Its learning objectives are to recognize file signatures, reason about chunk-based formats, verify checksums, make minimal byte-level repairs, and draw a justified conclusion from visual evidence. The flag is not disclosed in this README.

| Specification | Details |
| --- | --- |
| Event | CHRISTCTF · Room 2 |
| Category | Digital Forensics |
| Difficulty | Intermediate |
| Estimated time | 30–60 minutes |
| Player artifact | `archive_07` |
| Image format | PNG |
| Evidence scene | Original, fictional satellite-survey illustration |

## Investigation workflow

```mermaid
flowchart LR
    A["Evidence acquisition<br/>Preserve the original and record its hash"] -->
    B["File identification<br/>Inspect signature and byte patterns"] -->
    C["Binary analysis<br/>Map PNG chunks and integrity fields"] -->
    D["PNG reconstruction<br/>Repair the damaged structure on a copy"] -->
    E["Integrity verification<br/>Validate chunk CRCs and image decoding"] -->
    F["Visual investigation<br/>Interpret the survey map and derive the flag"]

    classDef stage fill:#14232b,stroke:#4b9b83,color:#f1f5f3,stroke-width:1.5px;
    class A,B,C,D,E,F stage;
    linkStyle default stroke:#79b9a2,stroke-width:2px;
```

The order matters: preserve first, use structural evidence to justify repairs, validate the result, and only then interpret the image.

## Technical highlights

- **Format identification:** The extensionless catalog name is intentionally uninformative; identify the artifact from its content.
- **PNG structure:** Inspect chunk lengths, types, payloads, and integrity fields rather than treating the file as an opaque blob.
- **Header reconstruction:** Use PNG format rules to reason about damaged identifying structure while preserving unrelated image data.
- **CRC-32 integrity:** Recalculate the PNG checksum over the correct chunk fields and confirm that the recovered structure validates.
- **Binary reconstruction:** Make a minimal, documented repair on a working copy and compare the result with independent validators.
- **Satellite-survey interpretation:** Examine a fictional terrain map and follow its marked grid-based investigative clue.
- **Reproducible generation:** Python and Pillow create the original map deterministically; the build packages only allowlisted player files.

## Tools and technologies

| Tool | Role |
| --- | --- |
| Python 3.10+ and Pillow | Deterministic map generation, build, and automated tests |
| `file` | Initial file-type triage |
| `xxd` | Hexadecimal inspection |
| `strings` | Plaintext-leakage triage; not a binary validator |
| `pngcheck` | PNG chunk and CRC verification |
| Hex editor (for example HxD, GHex, or Bless) | Careful byte inspection and repair |
| CyberChef | Optional hex conversion, file recognition, and CRC-32 calculations |
| `unzip` / `sha256sum` | Release archive and checksum verification |

CyberChef is optional and its documented operation names are checked against the official project. The challenge can be solved offline with local tools. See the [CyberChef workflows](docs/cyberchef.md) and [cross-platform guide](docs/cross-platform.md).

## Getting started

### Obtain the player materials

The published player package consists of the neutral-named `archive_07`, an incident briefing, and three tiered hints.

Download the current release assets directly from GitHub:

- [Player ZIP](https://github.com/shreyabn24-cyber/Digital-Forensics-CTF-/releases/latest/download/christctf-room2.zip)
- [Release manifest](https://github.com/shreyabn24-cyber/Digital-Forensics-CTF-/releases/latest/download/release-manifest.json)
- [SHA-256 checksums](https://github.com/shreyabn24-cyber/Digital-Forensics-CTF-/releases/latest/download/SHA256SUMS)

Verify and extract the downloaded ZIP:

```bash
sha256sum -c SHA256SUMS
unzip -t christctf-room2.zip
unzip -q christctf-room2.zip -d room2-player
cd room2-player
```

Alternatively, clone the source repository and use the player files in [`challenge/`](challenge/):

```bash
git clone https://github.com/shreyabn24-cyber/Digital-Forensics-CTF-.git
cd Digital-Forensics-CTF-/challenge
```

### Begin the investigation

Python is not required just to inspect the player artifact. On Kali or Ubuntu, install the standard tools with:

```bash
sudo apt update
sudo apt install -y file xxd binutils pngcheck unzip
```

Then preserve and examine the evidence:

```bash
cp archive_07 working_copy
sha256sum archive_07
file archive_07
xxd -g 1 -l 64 archive_07
strings -a archive_07
```

Keep `archive_07` unchanged, make repairs only to `working_copy`, and open hints in order when useful. `pngcheck` is most useful after a candidate reconstruction. The [Kali testing guide](docs/kali-testing.md) has further commands; the [Windows and Linux compatibility guide](docs/cross-platform.md) covers alternatives.

## Challenge service

The backend is independent of any frontend. It serves the built package at
`GET /api/package` and accepts JSON submissions at `POST /api/submit` with
`{"flag":"CHRISTCTF{...}"}`. It reads the canonical flag only from the
private `CHRISTCTF_FLAG` environment variable and never returns it. For local
use, build the release, set that secret through a protected environment, then
run `christctf-room2-server`; an independently hosted frontend can use the
optional exact-origin `CHRISTCTF_CORS_ORIGIN` setting.

## Learning outcomes

- Identify file formats from signatures and byte-level evidence.
- Read binary structures and reason about chunk boundaries.
- Recognize damaged headers without relying on filename extensions.
- Reconstruct PNG structure while preserving unrelated data.
- Calculate and validate CRC-32 checksums.
- Apply evidence-handling discipline and document changes.
- Interpret a visual clue with a repeatable, objective method.

## Project structure

| Path | Purpose |
| --- | --- |
| [`challenge/`](challenge/) | Player brief, evidence, and tiered hints |
| [`src/christctf_room2/`](src/christctf_room2/) | Image generation, corruption, validation, and build controller |
| [`tests/`](tests/) | Automated structural, reconstruction, and release tests |
| [`docs/`](docs/) | Architecture, forensics, CyberChef, platform, and release documentation |
| [`builder/`](builder/) | Local build entry point |
| [`scripts/`](scripts/) | Release audit tooling |

## Visuals and screenshots

The header artwork above is an original **schematic illustration** created for this README; it is not a screenshot or a copy of the challenge evidence. No screenshots of a CyberChef or hex-editor session are included, so the README does not imply those interfaces were demonstrated. The investigation flow is shown as a text-based Mermaid diagram for readability across screen sizes.

## Credits and project information

This is a student-developed digital forensics CTF project for CHRISTCTF.

- **Project maintainer:** [@shreyabn24-cyber](https://github.com/shreyabn24-cyber)

**Acknowledgements:** Pillow for Python image processing; the GCHQ CyberChef project for an optional analysis tool; and the PNG specification and open-source forensic utilities that support reproducible investigation.

---

<div align="center">

*Preserve the evidence. Follow the structure. Verify the conclusion.*

</div>
