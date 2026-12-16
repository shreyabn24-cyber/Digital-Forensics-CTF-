"""Deterministic synthetic satellite-survey map and visual coordinate clue."""

from __future__ import annotations

from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFont

CANVAS_SIZE = (1120, 790)
MAP_BOUNDS = (112, 92, 1022, 712)
GRID_SIZE = 5
POLYBIUS_ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"

_COLORS = {
    "water": (34, 86, 101),
    "pad": (194, 177, 139),
    "pad_outline": (62, 70, 59),
    "site_core": (27, 70, 83),
}


def decode_route(site_cells: list[tuple[int, int]]) -> str:
    """Decode 1-based (row, column) cells using a standard 5x5 Polybius square."""
    decoded = []
    for row, column in site_cells:
        if not (1 <= row <= GRID_SIZE and 1 <= column <= GRID_SIZE):
            raise ValueError(f"Survey cell is outside the 5x5 grid: {(row, column)}")
        decoded.append(POLYBIUS_ALPHABET[(row - 1) * GRID_SIZE + column - 1])
    return "".join(decoded)


def _cell_center(row: int, column: int) -> tuple[int, int]:
    left, top, right, bottom = MAP_BOUNDS
    width = (right - left) / GRID_SIZE
    height = (bottom - top) / GRID_SIZE
    return (
        round(left + (column - 0.5) * width),
        round(top + (row - 0.5) * height),
    )


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    fill: tuple[int, int, int],
    dash: int = 8,
    gap: int = 7,
    width: int = 2,
) -> None:
    distance = hypot(end[0] - start[0], end[1] - start[1])
    if distance == 0:
        return
    ux = (end[0] - start[0]) / distance
    uy = (end[1] - start[1]) / distance
    position = 0.0
    while position < distance:
        end_position = min(position + dash, distance)
        draw.line(
            (
                round(start[0] + ux * position),
                round(start[1] + uy * position),
                round(start[0] + ux * end_position),
                round(start[1] + uy * end_position),
            ),
            fill=fill,
            width=width,
        )
        position += dash + gap


def _draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int]) -> None:
    x = start[0] + (end[0] - start[0]) * 0.72
    y = start[1] + (end[1] - start[1]) * 0.72
    angle = atan2(end[1] - start[1], end[0] - start[0])
    size = 7
    tip = (round(x + cos(angle) * size), round(y + sin(angle) * size))
    left = (round(x + cos(angle + 2.45) * size), round(y + sin(angle + 2.45) * size))
    right = (round(x + cos(angle - 2.45) * size), round(y + sin(angle - 2.45) * size))
    draw.polygon((tip, left, right), fill=(218, 198, 151))


def _draw_terrain(image: Image.Image, seed: int) -> None:
    rng = random.Random(seed)
    left, top, right, bottom = MAP_BOUNDS
    draw = ImageDraw.Draw(image)

    texture = Image.new("RGB", (114, 78))
    texture_pixels = []
    for _ in range(114 * 78):
        shade = rng.randint(-16, 16)
        texture_pixels.append(
            (
                max(0, min(255, 87 + shade)),
                max(0, min(255, 105 + shade)),
                max(0, min(255, 66 + shade // 2)),
            )
        )
    texture.putdata(texture_pixels)
    texture = texture.resize((right - left, bottom - top), Image.Resampling.BICUBIC)
    image.paste(texture, (left, top))

    field_colors = [(119, 123, 75), (137, 128, 79), (103, 119, 73), (148, 137, 91)]
    for _ in range(33):
        x1 = rng.randint(left, right - 90)
        y1 = rng.randint(top, bottom - 70)
        x2 = min(right, x1 + rng.randint(55, 190))
        y2 = min(bottom, y1 + rng.randint(45, 130))
        skew = rng.randint(-35, 35)
        draw.polygon(
            ((x1, y1), (x2, y1 + skew), (x2 - 12, y2), (x1 + 8, y2 - skew)),
            fill=rng.choice(field_colors),
            outline=(104, 110, 75),
        )

    for _ in range(92):
        x = rng.randint(left + 8, right - 8)
        y = rng.randint(top + 8, bottom - 8)
        rx = rng.randint(8, 29)
        ry = rng.randint(6, 21)
        color = rng.choice([(47, 79, 56), (54, 87, 60), (62, 92, 62), (74, 99, 65)])
        draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=color)
        draw.ellipse((x - rx // 2, y - ry // 2, x + rx // 2, y + ry // 2), fill=(78, 105, 68))

    river = [
        (left - 10, top + 444),
        (left + 158, top + 410),
        (left + 314, top + 438),
        (left + 468, top + 375),
        (left + 610, top + 392),
        (left + 760, top + 327),
        (right + 10, top + 352),
    ]
    draw.line(river, fill=(41, 90, 105), width=25, joint="curve")
    draw.line(river, fill=(61, 113, 124), width=13, joint="curve")

    roads = [
        [(left - 12, top + 128), (left + 220, top + 182), (left + 425, top + 158),
         (left + 640, top + 208), (right + 10, top + 163)],
        [(left + 70, bottom + 7), (left + 240, top + 485), (left + 382, top + 315),
         (left + 538, top + 222), (left + 742, top + 120)],
        [(left + 517, bottom + 10), (left + 620, top + 500), (left + 803, top + 468),
         (right + 12, top + 526)],
    ]
    for road in roads:
        draw.line(road, fill=(76, 77, 62), width=12, joint="curve")
        draw.line(road, fill=(166, 151, 117), width=6, joint="curve")

    for _ in range(19):
        x = rng.randint(left + 24, right - 24)
        y = rng.randint(top + 24, bottom - 24)
        rx = rng.randint(8, 20)
        ry = rng.randint(6, 15)
        draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=_COLORS["water"])
        draw.arc((x - rx, y - ry, x + rx, y + ry), 0, 180, fill=(105, 133, 119), width=2)


def render_satellite_image(
    site_cells: list[tuple[int, int]],
    destination: Path,
    seed: int,
) -> None:
    """Draw a fictional overhead survey block with a grid and route of anomalies."""
    if not site_cells or len(set(site_cells)) != len(site_cells):
        raise ValueError("Survey route must contain distinct grid cells")
    for row, column in site_cells:
        if not (1 <= row <= GRID_SIZE and 1 <= column <= GRID_SIZE):
            raise ValueError(f"Survey cell is outside the 5x5 grid: {(row, column)}")

    image = Image.new("RGB", CANVAS_SIZE, (28, 37, 39))
    _draw_terrain(image, seed)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    route_points = [_cell_center(row, column) for row, column in site_cells]
    for start, end in zip(route_points, route_points[1:]):
        _draw_dashed_line(draw, start, end, (54, 52, 43), dash=11, gap=8, width=5)
        _draw_dashed_line(draw, start, end, (218, 198, 151), dash=6, gap=13, width=2)
        _draw_arrow(draw, start, end)

    for index, (x, y) in enumerate(route_points):
        radius = 16
        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            fill=_COLORS["pad"],
            outline=_COLORS["pad_outline"],
            width=2,
        )
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=_COLORS["water"])
        draw.rectangle((x - 2, y - 2, x + 2, y + 2), fill=_COLORS["site_core"])
        if index == 0:
            draw.polygon(
                ((x - 21, y - 21), (x - 14, y - 32), (x - 7, y - 21)),
                fill=(232, 220, 184),
                outline=(48, 54, 48),
            )
        if index == len(route_points) - 1:
            draw.rectangle((x + 11, y - 3, x + 17, y + 3), fill=(232, 220, 184))

    left, top, right, bottom = MAP_BOUNDS
    cell_width = (right - left) / GRID_SIZE
    cell_height = (bottom - top) / GRID_SIZE
    for index in range(GRID_SIZE + 1):
        x = round(left + index * cell_width)
        y = round(top + index * cell_height)
        draw.line((x, top, x, bottom), fill=(210, 216, 199), width=1)
        draw.line((left, y, right, y), fill=(210, 216, 199), width=1)
    draw.rectangle((left, top, right, bottom), outline=(222, 222, 206), width=2)

    for column in range(GRID_SIZE):
        x = round(left + (column + 0.5) * cell_width)
        draw.text((x, 74), chr(ord("A") + column), fill=(227, 228, 213), font=font, anchor="mm")
    for row in range(GRID_SIZE):
        y = round(top + (row + 0.5) * cell_height)
        draw.text((88, y), str(row + 1), fill=(227, 228, 213), font=font, anchor="mm")

    draw.text((48, 30), "ARCHIVED SURVEY  /  BLOCK 07", fill=(214, 218, 204), font=font)
    draw.text((48, 48), "ORTHO VIEW  |  GRID INTERVAL 1", fill=(166, 178, 163), font=font)
    draw.line((48, 766, 143, 766), fill=(213, 218, 201), width=3)
    draw.line((48, 760, 48, 772), fill=(213, 218, 201), width=2)
    draw.line((143, 760, 143, 772), fill=(213, 218, 201), width=2)
    draw.text((153, 766), "500 m", fill=(190, 197, 181), font=font, anchor="lm")
    draw.line((1052, 62, 1052, 91), fill=(223, 224, 207), width=2)
    draw.polygon(((1052, 52), (1046, 66), (1058, 66)), fill=(223, 224, 207))
    draw.text((1052, 42), "N", fill=(223, 224, 207), font=font, anchor="mm")

    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, format="PNG", optimize=False, compress_level=9)
