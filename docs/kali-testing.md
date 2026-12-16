# Kali Linux build and testing guide

The challenge is designed for Python 3 and standard Linux forensic utilities.

## Install prerequisites

On Kali Linux:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip file xxd binutils pngcheck unzip
```

`strings` is provided by `binutils`; `xxd` is commonly provided by the `xxd` package. If a package name differs for a Kali release, use `apt-cache search` to locate its package.

## Build and test

From the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[test]'
CHRISTCTF_FLAG='CHRISTCTF{YOUR_PRIVATE_FLAG}' christctf-room2-build
pytest
```

The build requires a flag in the specified format. It creates `challenge/evidence.bin`, `dist/christctf-room2.zip`, and local private solution files under `private/`. Do not distribute or commit the private directory.

## Inspect the player package

```bash
unzip -l dist/christctf-room2.zip
unzip -q dist/christctf-room2.zip -d /tmp/room2-player
file /tmp/room2-player/evidence.bin
xxd -g 1 -l 64 /tmp/room2-player/evidence.bin
strings -a /tmp/room2-player/evidence.bin | grep -i CHRISTCTF || true
pngcheck -v /tmp/room2-player/evidence.bin
```

The final two commands are expected not to print a plaintext flag and for the unmodified artifact not to validate as a PNG. They are triage checks, not a substitute for the full structural tests.

Run `python scripts/audit_release.py` to check archive membership and plaintext flag leakage. This script checks the release package only; `pytest` exercises the full build and reconstruction.
