"""Deterministic, metadata-free forensic evidence image generation."""

from pathlib import Path

from PIL import Image, ImageDraw

CANVAS_SIZE = (900, 200)
BACKGROUND = (13, 23, 34)
PANEL = (22, 38, 51)
GRID = (30, 48, 62)
ACCENT = (215, 72, 65)
FLAG_COLOR = (235, 241, 238)

_GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "{": ("00011", "00100", "00100", "11000", "00100", "00100", "00011"),
    "}": ("11000", "00100", "00100", "00011", "00100", "00100", "11000"),
}
_SCALE = 3
_ADVANCE = 6 * _SCALE


def flag_pixel_positions(flag: str, origin: tuple[int, int]) -> list[tuple[int, int]]:
    """Return foreground pixel coordinates in the project's fixed bitmap font."""
    x0, y0 = origin
    positions = []
    for index, character in enumerate(flag):
        try:
            glyph = _GLYPHS[character]
        except KeyError as exc:
            raise ValueError(f"Unsupported character in flag: {character!r}") from exc
        for row, pattern in enumerate(glyph):
            for column, value in enumerate(pattern):
                if value == "1":
                    for dy in range(_SCALE):
                        for dx in range(_SCALE):
                            positions.append(
                                (x0 + index * _ADVANCE + column * _SCALE + dx,
                                 y0 + row * _SCALE + dy)
                            )
    return positions


def flag_origin(flag: str) -> tuple[int, int]:
    width = max(0, len(flag) * _ADVANCE - _SCALE)
    return ((CANVAS_SIZE[0] - width) // 2, 91)


def render_evidence(flag: str, destination: Path) -> None:
    """Render the flag into a clean RGB PNG without text metadata."""
    if not flag.startswith("CHRISTCTF{") or not flag.endswith("}"):
        raise ValueError("Flag must use the CHRISTCTF{...} format")
    if len(flag) * _ADVANCE - _SCALE > CANVAS_SIZE[0] - 80:
        raise ValueError("Flag is too long to render on the evidence canvas")

    image = Image.new("RGB", CANVAS_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(image)

    # Technical evidence-card styling is built from fixed geometric elements.
    draw.rectangle((0, 0, 899, 5), fill=ACCENT)
    draw.rectangle((32, 27, 867, 172), fill=PANEL, outline=(58, 78, 91), width=1)
    for x in range(48, 853, 24):
        draw.line((x, 43, x, 156), fill=GRID, width=1)
    for y in range(44, 157, 24):
        draw.line((48, y, 851, y), fill=GRID, width=1)
    draw.rectangle((48, 44, 53, 155), fill=ACCENT)
    draw.rectangle((847, 44, 852, 155), fill=ACCENT)
    draw.rectangle((74, 67, 826, 141), outline=(79, 102, 113), width=1)

    for x, y in flag_pixel_positions(flag, flag_origin(flag)):
        image.putpixel((x, y), FLAG_COLOR)

    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, format="PNG", optimize=False, compress_level=9)
