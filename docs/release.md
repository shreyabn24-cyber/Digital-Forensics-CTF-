# Private build configuration and player release

## Private build inputs and outputs

The repository is public. Do not place a private config, original PNG, flag, or answer key under the repository—not even in an ignored directory. Store these files in an access-controlled directory outside the checkout, or in a separate private repository. The builder rejects config and output paths located inside the public checkout.

**Historical security note:** an earlier public draft revision of this project included first-generation banner evidence with its former demonstration flag rendered visibly, as well as a synthetic test flag. This upgrade replaces the active player artifact and uses a different private route, but it does not erase already-published Git/PR history. Do not use the historical draft as a live challenge release; repository-history cleanup requires maintainer authorization and must be completed separately if historical removal is required.

The maintainer-only JSON schema is:

```json
{
  "flag_suffix": "<uppercase letters>",
  "site_cells": [[1, 1], [1, 2], [1, 3]],
  "seed": 12345
}
```

Choose unique route cells whose row/column coordinates decode to the configured suffix in the standard 5×5 Polybius square. Keep the actual config private; this schema is illustrative only. Do not use the example cells as a challenge answer.

Build from the repository root:

```bash
python -m pip install -e '.[test]'
christctf-room2-build --private-config /secure/path/build-config.json \
  --private-dir /secure/path/room2-solution
pytest
```

The external private output contains `original.png`, a copy of the private build config, and `answer_key.md`. It includes the full flag, byte map, valid and corrupted CRCs, walkthrough, CyberChef recipe, Python repair method, expected utility outputs, and build instructions. Never commit or distribute this directory.

## Release output

The player archive is `dist/christctf-room2.zip`. Its only entries are:

- `archive_07`
- `README.txt`
- `hints/hint1.txt`
- `hints/hint2.txt`
- `hints/hint3.txt`

The archive excludes the original, answer key, private config, tests, build scripts, and development documentation. `dist/release-manifest.json` records member sizes and hashes; `dist/SHA256SUMS` records the ZIP and manifest hashes. These are generated alongside the ZIP, not included inside it.

Verify release membership and hashes:

```bash
python scripts/audit_release.py
unzip -l dist/christctf-room2.zip
sha256sum -c dist/SHA256SUMS
```

The challenge solution is intentionally recoverable from the map's visual coordinate sequence. The canonical flag is not present as plaintext in the player artifact, metadata, player docs, or release archive. The API reads it from the private `CHRISTCTF_FLAG` environment variable and never includes it in a response. The generated marker positions are the intended clue, not a shortcut. Git ignore rules do not secure a public repository; verify `git status` and tracked files before any commit.
