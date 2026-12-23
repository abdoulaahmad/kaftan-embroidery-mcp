"""Motifs: small grids designed as letters, mirrored by code so the symmetry is exact.

A designer (Claude, or a person) writes only part of a motif:

- "quarter": the top-left quarter, including the middle row and middle column.
  A 9 x 9 quarter becomes a 17 x 17 motif.
- "half": the left half, including the middle column. 9 wide becomes 17 wide.
- "full": the whole motif, used as written.

`build_motif` rejects grids that would sew badly or that are simply mistakes, and says
where the problem is so the designer can correct the grid and try again.
"""

from __future__ import annotations

from .grid import DEFAULT_PALETTE, EMPTY, Grid, GridError, check_palette

SYMMETRIES = ("quarter", "half", "full")


def expand(rows: list[str], symmetry: str) -> list[str]:
    """Mirror the written part into the full motif."""
    if symmetry == "full":
        return list(rows)
    wide = [row + row[-2::-1] for row in rows]  # the last column is the shared middle
    if symmetry == "half":
        return wide
    return wide + wide[-2::-1]  # the last row is the shared middle


def problems_in(
    rows: list[str],
    symmetry: str = "quarter",
    palette: dict[str, str] | None = None,
    size: int | None = 9,
) -> list[str]:
    """Everything wrong with a written motif, each as one sentence. Empty means it is fine."""
    found: list[str] = []
    if symmetry not in SYMMETRIES:
        return [f"symmetry must be one of {', '.join(SYMMETRIES)}, not {symmetry!r}."]
    try:
        palette = check_palette(palette or DEFAULT_PALETTE)
    except GridError as error:
        return [str(error)]
    if not rows or not all(isinstance(row, str) for row in rows):
        return ["rows must be a list of strings, one string per row of squares."]

    widths = {len(row) for row in rows}
    if len(widths) > 1:
        for number, row in enumerate(rows, 1):
            if len(row) != len(rows[0]):
                found.append(f"Row {number} has {len(row)} squares; row 1 has {len(rows[0])}.")
        return found
    width, height = len(rows[0]), len(rows)

    if size is not None:
        if symmetry == "quarter" and (width, height) != (size, size):
            found.append(
                f"A quarter must be {size} x {size} squares; this one is {width} wide and {height} tall."
            )
        if symmetry == "half" and width != size:
            found.append(f"A half must be {size} squares wide; this one is {width}.")
    elif symmetry == "quarter" and width != height:
        found.append(f"A quarter must be square; this one is {width} wide and {height} tall.")
    if width < 2 or height < 2:
        found.append("The grid is too small to be a motif.")

    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in palette and ch not in (EMPTY, " "):
                found.append(
                    f"Row {y + 1}, column {x + 1} holds {ch!r}. Use only "
                    f"{', '.join(palette)} or \".\" for empty."
                )
    if found:
        return found

    full = Grid.from_rows(expand(rows, symmetry), palette)
    if not full.cells:
        return ["The grid is empty."]
    for (x, y) in full.floating():
        found.append(
            f"The square at row {y + 1}, column {x + 1} of the finished motif floats on its own. "
            "Join it to a neighbour, even at a corner, or remove it."
        )
    return found


def build_motif(
    rows: list[str],
    symmetry: str = "quarter",
    palette: dict[str, str] | None = None,
    size: int | None = 9,
    meta: dict | None = None,
) -> Grid:
    """Check a written motif and return the finished grid. Raises GridError listing every problem."""
    found = problems_in(rows, symmetry, palette, size)
    if found:
        raise GridError(" ".join(found))
    grid = Grid.from_rows(expand(rows, symmetry), palette, meta=meta)
    grid.meta.setdefault("symmetry", symmetry)
    return grid


def trims_in(grid: Grid) -> int:
    """Thread trims the grid will need: one less than the number of separate groups of each colour."""
    return sum(max(len(grid.components(colour)) - 1, 0) for colour in grid.colours())


# ---------------------------------------------------------------------------
# Built-in motifs. Each is the top-left quarter of a 17 x 17 motif.
# G is gold, L is lavender. Drawn so that the gold of each motif is one joined
# group wherever the design allows, which keeps the trims low.
# ---------------------------------------------------------------------------

BUILTIN_QUARTERS: dict[str, list[str]] = {
    "star": [
        "....G....",
        "....GG...",
        "....GGG..",
        "....GGGG.",
        "GGGGLGGGG",
        ".GGGGLGGG",
        "..GGGGLGG",
        "...GGGGLG",
        "....GGGGL",
    ],
    "tulip_medallion": [
        "......L.L",
        "......LLL",
        "......LLL",
        ".....G.LL",
        "....G...G",
        "...G.G..G",
        "LLL...GGG",
        ".LLL..G.G",
        "LLLLGGGGG",
    ],
    "diamond": [
        "........G",
        ".......GG",
        "......GG.",
        ".....GG..",
        "....GG..L",
        "...GG..LL",
        "..GG..LL.",
        ".GG..LL.G",
        "GG..LL.GG",
    ],
    "petal_flower": [
        ".........",
        "...GGG...",
        "..GLLLG..",
        ".GLLLLLG.",
        ".GLLLLLG.",
        ".GLLLLLG.",
        "..GLLLG..",
        "...GGG.GG",
        ".......GG",
    ],
    "cross": [
        ".....GGGG",
        "......GGG",
        "...L...GG",
        "..LLL..GG",
        "...L...GG",
        "G......GG",
        "GG.....GL",
        "GGGGGGGLL",
        "GGGGGGLLL",
    ],
    "leaf_star": [
        "........G",
        ".G......G",
        "..GG...GL",
        "..G.G..GL",
        "...G.G.GL",
        "....GG.GL",
        "......GGL",
        "..GGGGGGL",
        "GGLLLLLLL",
    ],
}


def builtin(name: str) -> Grid:
    grid = build_motif(BUILTIN_QUARTERS[name], "quarter", meta={"kind": "motif", "source": "built-in"})
    return grid
