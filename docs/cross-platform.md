# Cross-platform tools

The challenge can be solved without a paid application or network access.

## Linux and Kali

Install Python 3, Pillow, `file`, `xxd`, `strings`, `pngcheck`, and `unzip` using the distribution package manager. Use Python or a hex editor for careful byte edits.

## Ubuntu

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip file xxd binutils pngcheck unzip
```

## Windows 10/11

- Install Python 3.10+ from the official Python distribution and create a virtual environment before installing project dependencies.
- HxD is an optional free hex editor; a text editor is not suitable for editing binary offsets.
- Use PowerShell `Get-FileHash .\evidence.bin -Algorithm SHA256` to record the original hash.
- Use Python's `struct` and `zlib.crc32` to verify CRC-32; `pngcheck` builds are available through common Windows package managers.
- CyberChef may be used in a browser or saved locally for offline use.

Windows PowerShell example for dependency setup:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
pytest
```

For the maintainer build, pass external private paths with `--private-config` and `--private-dir`; do not store them beneath the checkout.
