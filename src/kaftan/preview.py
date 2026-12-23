"""Previews: pictures to check before anything is sewn.

`render_file` draws the stitches of the finished machine file itself, so the picture
shows what the machine has been told to do. `render_grid` draws a design that has
not been digitized yet.
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .dstio import read_file
from .grid import Grid, GridError, thread_hex

FABRIC = "#F3EFE6"
DEFAULT_THREADS = ["gold", "lavender", "silver", "navy", "red", "green"]
THREAD_MM = 0.38  # drawn width of one thread
MARGIN_MM = 4.0
SMOOTH = 3  # draw this many times larger, then shrink, for smooth lines
MAX_SIDE_PX = 1600


def _png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def _scale_bar(image: Image.Image, px_per_mm: float) -> None:
    """A 10 mm bar in the bottom-left corner, drawn on the finished picture so the label stays sharp."""
    length = 10 * px_per_mm
    if length < 20 or image.height < 60:
        return
    draw = ImageDraw.Draw(image)
    ink, x, y = "#6B665C", 10, image.height - 14
    draw.line([(x, y), (x + length, y)], fill=ink, width=2)
    for end in (x, x + length):
        draw.line([(end, y - 5), (end, y + 5)], fill=ink, width=2)
    draw.text((x + length + 8, y), "10 mm", fill=ink, font=ImageFont.load_default(size=13), anchor="lm")


def render_file(
    path: Path,
    colours: list[str] | None = None,
    px_per_mm: float | None = None,
    region_mm: tuple[float, float, float, float] | None = None,
    fabric: str = FABRIC,
) -> tuple[bytes, dict]:
    """Draw a machine file. Returns PNG bytes and facts about the picture.

    region_mm is (left, top, width, height) measured from the design's top-left corner,
    for a closer look at part of a long piece.
    """
    data = read_file(Path(path))
    points = [p for block in data.blocks for run in block.runs for p in run]
    left = min(p[0] for p in points) / 10
    top = min(p[1] for p in points) / 10
    width = max(p[0] for p in points) / 10 - left
    height = max(p[1] for p in points) / 10 - top
    if region_mm:
        rx, ry, rw, rh = region_mm
        if rw <= 0 or rh <= 0:
            raise GridError("region_mm needs a positive width and height.")
        view_left, view_top, view_w, view_h = left + rx, top + ry, rw, rh
    else:
        view_left, view_top = left - MARGIN_MM, top - MARGIN_MM
        view_w, view_h = width + 2 * MARGIN_MM, height + 2 * MARGIN_MM

    if px_per_mm is None:
        px_per_mm = max(3.0, min(16.0, MAX_SIDE_PX / max(view_w, view_h)))
    px_per_mm = max(1.0, min(40.0, float(px_per_mm)))
    if max(view_w, view_h) * px_per_mm > 4000:
        px_per_mm = 4000 / max(view_w, view_h)
    scale = px_per_mm * SMOOTH
    size = (max(1, round(view_w * scale)), max(1, round(view_h * scale)))
    image = Image.new("RGB", size, thread_hex(fabric))
    draw = ImageDraw.Draw(image)
    line = max(1, round(THREAD_MM * scale))
    names = list(colours or []) + DEFAULT_THREADS
    for index, block in enumerate(data.blocks):
        ink = thread_hex(names[index % len(names)])
        for run in block.runs:
            if len(run) < 2:
                continue
            xy = [((x / 10 - view_left) * scale, (y / 10 - view_top) * scale) for x, y in run]
            draw.line(xy, fill=ink, width=line, joint="curve")
    final = (max(1, round(size[0] / SMOOTH)), max(1, round(size[1] / SMOOTH)))
    image = image.resize(final, Image.LANCZOS)
    if not region_mm:
        _scale_bar(image, px_per_mm)
    facts = {
        "file": str(data.path),
        "design_mm": [round(width, 1), round(height, 1)],
        "shown_mm": [round(view_w, 1), round(view_h, 1)],
        "px_per_mm": round(px_per_mm, 2),
        "image_px": list(final),
        "threads_drawn": [names[i % len(names)] for i in range(len(data.blocks))],
    }
    return _png(image), facts


def render_grid(grid: Grid, cell_px: int | None = None, fabric: str = FABRIC) -> bytes:
    """Draw a grid as crosses, one per square."""
    if cell_px is None:
        cell_px = max(3, min(22, 900 // max(grid.width, grid.height, 1)))
    scale = cell_px * SMOOTH
    pad = scale
    size = (grid.width * scale + 2 * pad, grid.height * scale + 2 * pad)
    image = Image.new("RGB", size, thread_hex(fabric))
    draw = ImageDraw.Draw(image)
    line = max(1, round(scale * 0.2))
    inks = {letter: thread_hex(colour) for letter, colour in grid.palette.items()}
    for (x, y), letter in grid.cells.items():
        x0, y0 = pad + x * scale, pad + y * scale
        x1, y1 = x0 + scale, y0 + scale
        draw.line([(x0, y0), (x1, y1)], fill=inks[letter], width=line)
        draw.line([(x1, y0), (x0, y1)], fill=inks[letter], width=line)
    final = (size[0] // SMOOTH, size[1] // SMOOTH)
    return _png(image.resize(final, Image.LANCZOS))
