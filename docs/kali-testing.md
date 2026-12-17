# Kali Linux testing guide

## Install

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip file xxd binutils pngcheck unzip curl
```

`strings` is part of `binutils`; `xxd` and `pngcheck` may be packaged separately.

## Player investigation

Obtain the backend URL from the event organizer, check the service and its
public metadata, then download and extract the player package:

```bash
export CHRISTCTF_API_URL="https://<event-api-host>"
curl -fsS "$CHRISTCTF_API_URL/api/health"
curl -fsS "$CHRISTCTF_API_URL/api/metadata"
curl -fL "$CHRISTCTF_API_URL/api/package" -o christctf-room2.zip
unzip -l christctf-room2.zip
unzip -t christctf-room2.zip
unzip -q christctf-room2.zip -d /tmp/room2-player
cd /tmp/room2-player
cp archive_07 working_copy
sha256sum archive_07
file archive_07
xxd -g 1 -l 64 archive_07
strings -a archive_07
```

After your independently justified repair, validate the copy:

```bash
file recovered.png
pngcheck -v recovered.png
```

The original artifact is intentionally rejected by PNG validators. A successful reconstruction should be identified as a 1120 × 790 RGB PNG with valid IHDR, IDAT, and IEND CRCs. Then follow the ordered survey markings and compare the decoded message with the incident timeline.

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

## Backend API

Set the canonical flag in a secret manager or protected environment (never in
the repository), then run:

```bash
CHRISTCTF_FLAG='CHRISTCTF{...}' christctf-room2-server \
  --archive dist/christctf-room2.zip --host 127.0.0.1 --port 8080
```

The frontend-independent API provides:

- `GET /api/health` for service readiness.
- `GET /api/metadata` for public challenge title, category, difficulty, and submission format.
- `GET /api/package` for the allowlisted player ZIP.
- `POST /api/submit` with a JSON object such as `{"flag":"CHRISTCTF{...}"}`.

The submission response reports success or failure but never returns the
canonical flag or answer key. Set `CHRISTCTF_CORS_ORIGIN` to the exact
frontend origin when a separately hosted frontend needs browser access; use
HTTPS and deployment-level rate limiting when exposing the service publicly.

See [the cross-platform guide](cross-platform.md) for Ubuntu and Windows notes. The whole player solve is possible offline with local tools.
