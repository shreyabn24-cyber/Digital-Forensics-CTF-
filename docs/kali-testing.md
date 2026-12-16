# Kali Linux testing guide

## Install

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip file xxd binutils pngcheck unzip
```

`strings` is part of `binutils`; `xxd` and `pngcheck` may be packaged separately.

## Player investigation

Extract the player archive and work from a copy:

```bash
unzip -l dist/christctf-room2.zip
unzip -q dist/christctf-room2.zip -d /tmp/room2-player
cd /tmp/room2-player
cp evidence.bin working.bin
sha256sum evidence.bin
file evidence.bin
xxd -g 1 -l 64 evidence.bin
strings -a evidence.bin
```

After your independently justified repair, validate the copy:

```bash
file recovered.png
pngcheck -v recovered.png
```

The original artifact is intentionally rejected by PNG validators. A successful reconstruction should be identified as a 1120 × 790 RGB PNG with valid IHDR, IDAT, and IEND CRCs.

## Maintainer build and test

Private config and solution output must be placed outside the repository:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
christctf-room2-build --private-config /secure/path/build-config.json \
  --private-dir /secure/path/room2-solution
pytest
python scripts/audit_release.py
(cd dist && sha256sum -c SHA256SUMS)
```

See [the cross-platform guide](cross-platform.md) for Ubuntu and Windows notes. The whole player solve is possible offline with local tools.
