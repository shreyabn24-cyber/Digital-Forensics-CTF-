# CHRISTCTF Room 2 — The Corrupted Evidence

An intermediate digital forensics challenge built around a damaged PNG and a fictional satellite-survey scene. Players identify the format, reason through PNG chunks and CRC-32, then use the recovered map's survey route to derive the flag.

## Repository layout

- `challenge/` — player brief, hints, and the distributable `evidence.bin`.
- `src/christctf_room2/` — image generation, deliberate corruption, validation, and release build.
- `builder/` — repository-local build entry point.
- `tests/` — deterministic-generation, CRC, reconstruction, and release checks.
- `docs/` — developer, forensic, CyberChef, cross-platform, and release guides.
- `scripts/` — release auditing.

## Maintainer build

Python 3.10+ and Pillow are required. The flag suffix, survey route, original image, and answer key are private inputs/outputs and must stay outside this public repository.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
christctf-room2-build --private-config /secure/path/build-config.json \
  --private-dir /secure/path/room2-solution
pytest
```

See [private build configuration and release instructions](docs/release.md). Never commit private config, source imagery, or answer-key output. `.gitignore` is only a safeguard, not a security boundary.

## Development

See [architecture](docs/architecture.md), [CyberChef workflows](docs/cyberchef.md), and [cross-platform guide](docs/cross-platform.md).
