# CHRISTCTF Room 2 — The Corrupted Evidence

An intermediate-to-advanced digital forensics challenge about identifying and reconstructing a structurally damaged PNG. The player package is in `challenge/`; source, build instructions, and Kali guidance are in `src/`, `builder/`, and `docs/`.

## Build

Python 3.10+ and Pillow are required.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
CHRISTCTF_FLAG='CHRISTCTF{YOUR_PRIVATE_FLAG}' christctf-room2-build
```

Provide a private flag through `CHRISTCTF_FLAG` or `--flag`. The build writes the original PNG, flag configuration, and walkthrough only to ignored `private/`, and creates the player ZIP at `dist/christctf-room2.zip`. Never distribute `private/`.

## Development

```bash
python -m pip install -e '.[test]'
pytest
```

See [the project plan](PROJECT_PLAN.md), [architecture](docs/architecture.md), and [Kali testing guide](docs/kali-testing.md).
