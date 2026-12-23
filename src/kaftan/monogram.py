"""Monograms: customer initials set from real fonts.

An AI picture of a letter is usually a little wrong. Here the letter shapes come from a
font file, and each letter is laid over the grid: a square becomes a cross when the
letter covers enough of it. The result is an ordinary grid, so initials are digitized,
checked and previewed exactly like any other motif.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .grid import Grid, GridError, check_palette

SAMPLE = 12  # pixels measured along each side of one square
MIN_ROWS = 7  # below this a capital letter is no longer readable in crosses
MAX_ROWS = 120
FONT_TYPES = (".ttf", ".otf", ".ttc")


def font_folders(extra: Path | None = None) -> list[Path]:
    folders = []
    if extra:
        folders.append(Path(extra))
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if windir:
        folders.append(Path(windir) / "Fonts")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        folders.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
    folders += [
        Path("/Library/Fonts"),
        Path("/System/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local" / "share" / "fonts",
        Path.home() / ".fonts",
    ]
    return [folder for folder in folders if folder.is_dir()]


@lru_cache(maxsize=4)
def _catalogue(folders: tuple[str, ...]) -> dict[str, str]:
    """Display name -> file path, for every font that can be opened."""
    fonts: dict[str, str] = {}
    for folder in folders:
        for path in sorted(Path(folder).rglob("*")):
            if path.suffix.lower() not in FONT_TYPES:
                continue
            try:
                family, style = ImageFont.truetype(str(path), 20).getname()
            except Exception:
                continue  # not a font Pillow can open
            if not family:
                continue
            name = family if (style or "Regular") == "Regular" else f"{family} {style}"
            fonts.setdefault(name, str(path))
    return fonts


def list_fonts(extra: Path | None = None) -> dict[str, str]:
    return _catalogue(tuple(str(folder) for folder in font_folders(extra)))


def find_font(font: str, extra: Path | None = None) -> tuple[str, str]:
    """Return (display name, file path) for a font name or a path to a font file."""
    candidate = Path(font)
    if candidate.suffix.lower() in FONT_TYPES and candidate.is_file():
        return candidate.stem, str(candidate)
    fonts = list_fonts(extra)
    wanted = " ".join(font.lower().split())
    by_lower = {name.lower(): name for name in fonts}
    if wanted in by_lower:
        return by_lower[wanted], fonts[by_lower[wanted]]
    close = sorted(name for name in fonts if wanted in name.lower() or name.lower() in wanted)
    if not close:
        first_word = wanted.split(" ")[0] if wanted else ""
        close = sorted(name for name in fonts if first_word and first_word in name.lower())
    hint = (
        "Did you mean: " + ", ".join(close[:12]) + "?"
        if close
        else "Some fonts on this computer: " + ", ".join(sorted(fonts)[:25]) + "."
    )
    raise GridError(f"No font named {font!r} was found. {hint} You can also give the path to a .ttf or .otf file.")


def _letter(font: ImageFont.FreeTypeFont, char: str, coverage: float) -> tuple[list[list[bool]], int]:
    """One letter as rows of filled squares, and how many rows sit above the baseline."""
    left, top, right, bottom = font.getbbox(char, anchor="ls")
    if right <= left or bottom <= top:
        raise GridError(f"The font has no shape for {char!r}.")
    rows_above = max(0, -(-(-top) // SAMPLE))  # ceiling
    rows_below = max(0, -(-bottom // SAMPLE))
    columns = -(-(right - left) // SAMPLE)
    image = Image.new("L", (columns * SAMPLE, (rows_above + rows_below) * SAMPLE), 0)
    ImageDraw.Draw(image).text((-left, rows_above * SAMPLE), char, fill=255, font=font, anchor="ls")
    small = image.resize((columns, rows_above + rows_below), Image.BOX)
    pixels = small.load()
    threshold = coverage * 255
    filled = [[pixels[x, y] >= threshold for x in range(columns)] for y in range(rows_above + rows_below)]
    return filled, rows_above


def build_monogram(
    initials: str,
    font: str = "Georgia Bold",
    height_mm: float = 30.0,
    cross_mm: float = 2.0,
    colour: str = "G",
    palette: dict[str, str] | None = None,
    spacing: int = 1,
    coverage: float = 0.5,
    fonts_folder: Path | None = None,
) -> Grid:
    """Set initials on the grid.

    height_mm is the height of a capital letter. `coverage` is how much of a square a
    letter must cover to become a cross: lower it (to about 0.35) if thin strokes
    vanish, raise it (to about 0.65) if the letters look heavy.
    """
    text = "".join(initials.split())
    if not text:
        raise GridError("Give the initials to set, such as \"AB\".")
    if len(text) > 6:
        raise GridError("A monogram holds up to 6 characters.")
    palette = check_palette(palette or {"G": "gold", "L": "lavender"})
    if colour not in palette:
        raise GridError(f"Colour {colour!r} is not in the palette ({', '.join(palette)}).")
    if not (0.15 <= coverage <= 0.9):
        raise GridError("coverage must be between 0.15 and 0.9.")
    rows = int(height_mm / cross_mm + 0.5)
    if rows < MIN_ROWS:
        raise GridError(
            f"At {cross_mm} mm a cross, {height_mm} mm is only {rows} crosses tall, too few to read. "
            f"Make the letters at least {MIN_ROWS * cross_mm:g} mm tall or use a smaller cross."
        )
    if rows > MAX_ROWS:
        raise GridError(f"{rows} crosses tall is more than the limit of {MAX_ROWS}. Use a larger cross.")
    name, path = find_font(font, fonts_folder)

    # Choose the font size that makes a capital H exactly `rows` squares tall.
    probe = ImageFont.truetype(path, 1000)
    _, cap_top, _, _ = probe.getbbox("H", anchor="ls")
    if cap_top >= 0:
        raise GridError(f"The font {name} has no capital letters to measure.")
    loaded = ImageFont.truetype(path, max(8, round(1000 * rows * SAMPLE / -cap_top)))

    letters = [_letter(loaded, char, coverage) for char in text]
    above = max(rows_above for _, rows_above in letters)
    below = max(len(filled) - rows_above for filled, rows_above in letters)
    width = sum(len(filled[0]) for filled, _ in letters) + spacing * (len(letters) - 1)
    grid = Grid(width, above + below, {}, palette, cross_mm,
                {"kind": "monogram", "initials": text, "font": name, "letter_rows": rows})
    x = 0
    for filled, rows_above in letters:
        offset = above - rows_above
        for y, line in enumerate(filled):
            for dx, on in enumerate(line):
                if on:
                    grid.cells[(x + dx, y + offset)] = colour
        x += len(filled[0]) + spacing
    for cell in grid.floating():
        del grid.cells[cell]
    if not grid.cells:
        raise GridError("Nothing was left of the letters at this size. Lower coverage or make them larger.")
    cropped = grid.cropped()
    cropped.meta["separate_pieces"] = len(cropped.components(colour))
    return cropped
