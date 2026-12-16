# Release and private-data handling

The release is `dist/christctf-room2.zip`. Its only permitted members are:

- `evidence.bin`
- `README.txt`

The generated original image, exact flag configuration, and official solution are written to `private/`, which is ignored by `.gitignore`. The release builder uses a strict allowlist rather than archiving a project directory. Verify contents with `unzip -l` or `python scripts/audit_release.py` before sharing.

The visible flag is intentionally present in the image pixels and therefore recoverable by solving the challenge. It must not be stored in PNG text metadata or player-facing plaintext. Run `strings -a FILE | grep -i CHRISTCTF` on each released file as a triage check: the binary evidence should produce no match; `README.txt` matches only its project title and required `CHRISTCTF{...}` format. Those brief matches disclose no answer. On the generated package, these are the two expected `README.txt` matches, and `evidence.bin` has none. `python scripts/audit_release.py` checks the exact configured flag against all archive members, avoiding a false positive on the required format label.

When distributing source publicly, do not add generated `private/` content or a real flag to tracked source. Supply the build flag through a protected local environment variable. The player ZIP is not a private solution package.
