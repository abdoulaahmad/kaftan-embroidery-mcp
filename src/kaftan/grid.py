"""The grid: the one representation every step of the pipeline shares.

A grid is a rectangle of squares. Each filled square holds one capital letter that
names a thread colour, and becomes exactly one cross-stitch. Rows are written as
strings, with "." for an empty square:

    ..G..
    .GLG.
    ..G..
"""

from __future__ import annotations

from dataclasses import dataclass, field

EMPTY = "."

# Named threads, for previews only: DST files do not store colours.
THREADS = {
    "gold": "#B8892D",
    "lavender": "#9A7FCB",
    "white": "#F4F4EE",
    "cream": "#E8DBBB",
    "silver": "#A9ACB0",
    "black": "#1C1C1C",
    "navy": "#1F2A52",
    "blue": "#2F5FA8",
    "teal": "#1F7A7A",
    "green": "#2F6B3A",
    "red": "#B3262B",
    "maroon": "#6B1F2A",
    "pink": "#D98AA8",
    "purple": "#5B3A8C",
    "brown": "#6B4A2B",
}

# Letter -> thread. The order is the sewing order: gold first, then lavender.
DEFAULT_PALETTE = {"G": "gold", "L": "lavender"}

Cell = tuple[int, int]  # (column, row); row 0 is the top


class GridError(ValueError):
    """A grid that cannot be used, with a message written for the person fixing it."""


def thread_hex(colour: str) -> str:
    """Return "#RRGGBB" for a thread name or a hex string."""
    value = colour.strip()
    if value.lower() in THREADS:
        return THREADS[value.lower()]
    digits = value.lstrip("#")
    if len(digits) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in digits):
        return "#" + digits.upper()
    raise GridError(
        f"Unknown thread colour {colour!r}. Use a hex value such as #B8892D or one of: "
        + ", ".join(sorted(THREADS))
    )


def check_palette(palette: dict[str, str]) -> dict[str, str]:
    if not palette:
        raise GridError("The palette is empty. Give at least one letter, such as {\"G\": \"gold\"}.")
    for letter, colour in palette.items():
        if len(letter) != 1 or not ("A" <= letter <= "Z"):
            raise GridError(f"Palette key {letter!r} must be one capital letter A-Z.")
        thread_hex(colour)
    return dict(palette)


@dataclass
class Grid:
    width: int
    height: int
    cells: dict[Cell, str] = field(default_factory=dict)
    palette: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_PALETTE))
    cross_mm: float | None = None  # intended size of one cross, if the design has one
    meta: dict = field(default_factory=dict)

    # ---- text form ---------------------------------------------------------

    @classmethod
    def from_rows(
        cls,
        rows: list[str],
        palette: dict[str, str] | None = None,
        cross_mm: float | None = None,
        meta: dict | None = None,
    ) -> "Grid":
        palette = check_palette(palette or DEFAULT_PALETTE)
        if not rows:
            raise GridError("The grid has no rows.")
        width = len(rows[0])
        cells: dict[Cell, str] = {}
        for y, row in enumerate(rows):
            if len(row) != width:
                raise GridError(
                    f"Row {y + 1} has {len(row)} squares but row 1 has {width}. Every row must be the same length."
                )
            for x, ch in enumerate(row):
                if ch in (EMPTY, " "):
                    continue
                if ch not in palette:
                    raise GridError(
                        f"Row {y + 1}, column {x + 1} holds {ch!r}, which is not in the palette "
                        f"({', '.join(palette)}). Use \".\" for an empty square."
                    )
                cells[(x, y)] = ch
        return cls(width, len(rows), cells, palette, cross_mm, dict(meta or {}))

    def rows(self) -> list[str]:
        return [
            "".join(self.cells.get((x, y), EMPTY) for x in range(self.width))
            for y in range(self.height)
        ]

    def to_dict(self) -> dict:
        data = {
            "width": self.width,
            "height": self.height,
            "palette": self.palette,
            "rows": self.rows(),
        }
        if self.cross_mm is not None:
            data["cross_mm"] = self.cross_mm
        if self.meta:
            data["meta"] = self.meta
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Grid":
        return cls.from_rows(
            data["rows"], data.get("palette"), data.get("cross_mm"), data.get("meta")
        )

    # ---- facts -------------------------------------------------------------

    def colours(self) -> list[str]:
        """Letters in use, in sewing order."""
        used = set(self.cells.values())
        return [letter for letter in self.palette if letter in used]

    def count(self, colour: str | None = None) -> int:
        if colour is None:
            return len(self.cells)
        return sum(1 for value in self.cells.values() if value == colour)

    def bbox(self) -> tuple[int, int, int, int] | None:
        """(left, top, right, bottom) of the filled squares, right and bottom exclusive."""
        if not self.cells:
            return None
        xs = [x for x, _ in self.cells]
        ys = [y for _, y in self.cells]
        return min(xs), min(ys), max(xs) + 1, max(ys) + 1

    def size_mm(self, cross_mm: float | None = None) -> tuple[float, float]:
        size = cross_mm or self.cross_mm
        if not size:
            raise GridError("This grid has no cross size. Give cross_mm.")
        return round(self.width * size, 2), round(self.height * size, 2)

    def floating(self) -> list[Cell]:
        """Squares that touch no other square, even at a corner."""
        alone = []
        for (x, y) in self.cells:
            if not any(
                (x + dx, y + dy) in self.cells
                for dx in (-1, 0, 1)
                for dy in (-1, 0, 1)
                if (dx, dy) != (0, 0)
            ):
                alone.append((x, y))
        return sorted(alone, key=lambda c: (c[1], c[0]))

    def components(self, colour: str) -> list[list[Cell]]:
        """Groups of one colour's squares that touch, corners included.

        Each group sews as one unbroken length of thread; moving to the next needs a trim.
        """
        todo = {cell for cell, value in self.cells.items() if value == colour}
        groups = []
        while todo:
            seed = min(todo, key=lambda c: (c[1], c[0]))
            todo.discard(seed)
            group, frontier = [seed], [seed]
            while frontier:
                x, y = frontier.pop()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        other = (x + dx, y + dy)
                        if other in todo:
                            todo.discard(other)
                            group.append(other)
                            frontier.append(other)
            groups.append(sorted(group, key=lambda c: (c[1], c[0])))
        return groups

    # ---- building ----------------------------------------------------------

    def copy(self) -> "Grid":
        return Grid(self.width, self.height, dict(self.cells), dict(self.palette), self.cross_mm, dict(self.meta))

    def cropped(self) -> "Grid":
        """The same grid without its empty margins."""
        box = self.bbox()
        if box is None:
            return self.copy()
        left, top, right, bottom = box
        cells = {(x - left, y - top): value for (x, y), value in self.cells.items()}
        return Grid(right - left, bottom - top, cells, dict(self.palette), self.cross_mm, dict(self.meta))

    def mirrored(self, horizontal: bool = True) -> "Grid":
        if horizontal:
            cells = {(self.width - 1 - x, y): v for (x, y), v in self.cells.items()}
        else:
            cells = {(x, self.height - 1 - y): v for (x, y), v in self.cells.items()}
        return Grid(self.width, self.height, cells, dict(self.palette), self.cross_mm, dict(self.meta))

    def rotated(self) -> "Grid":
        """A quarter turn clockwise."""
        cells = {(self.height - 1 - y, x): v for (x, y), v in self.cells.items()}
        return Grid(self.height, self.width, cells, dict(self.palette), self.cross_mm, dict(self.meta))

    def recoloured(self, mapping: dict[str, str]) -> "Grid":
        cells = {cell: mapping.get(v, v) for cell, v in self.cells.items()}
        return Grid(self.width, self.height, cells, dict(self.palette), self.cross_mm, dict(self.meta))

    def clashes(self, other: "Grid", x: int, y: int, clearance: int = 0) -> list[Cell]:
        """Squares of `other`, placed at (x, y), that land on or within `clearance` of filled squares."""
        hits = []
        for (ox, oy) in other.cells:
            px, py = x + ox, y + oy
            if any(
                (px + dx, py + dy) in self.cells
                for dx in range(-clearance, clearance + 1)
                for dy in range(-clearance, clearance + 1)
            ):
                hits.append((px, py))
        return hits

    def paste(self, other: "Grid", x: int, y: int) -> None:
        """Place `other` with its top-left square at (x, y). It must fit."""
        if x < 0 or y < 0 or x + other.width > self.width or y + other.height > self.height:
            raise GridError(
                f"A {other.width} x {other.height} piece does not fit at column {x + 1}, row {y + 1} "
                f"of a {self.width} x {self.height} grid."
            )
        for letter, colour in other.palette.items():
            if letter in self.palette:
                if thread_hex(self.palette[letter]) != thread_hex(colour) and other.count(letter):
                    raise GridError(
                        f"Letter {letter} means {self.palette[letter]} in one grid and {colour} in the other."
                    )
            elif other.count(letter):
                self.palette[letter] = colour
        for (ox, oy), value in other.cells.items():
            self.cells[(x + ox, y + oy)] = value

    def largest_empty_rect(self, clearance: int = 1) -> tuple[int, int, int, int] | None:
        """(left, top, right, bottom) of the biggest empty rectangle inside the filled area's bounding box.

        Squares within `clearance` of a filled square count as taken.
        """
        box = self.bbox()
        if box is None:
            return 0, 0, self.width, self.height
        left, top, right, bottom = box
        taken = set()
        for (x, y) in self.cells:
            for dx in range(-clearance, clearance + 1):
                for dy in range(-clearance, clearance + 1):
                    taken.add((x + dx, y + dy))
        best, best_area = None, 0
        heights = [0] * (right - left)
        for y in range(top, bottom):
            for i in range(right - left):
                heights[i] = 0 if (left + i, y) in taken else heights[i] + 1
            stack: list[int] = []
            for i in range(len(heights) + 1):
                current = heights[i] if i < len(heights) else 0
                while stack and heights[stack[-1]] >= current:
                    h = heights[stack.pop()]
                    start = stack[-1] + 1 if stack else 0
                    area = h * (i - start)
                    if area > best_area:
                        best_area = area
                        best = (left + start, y - h + 1, left + i, y + 1)
                stack.append(i)
        return best
