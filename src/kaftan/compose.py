"""Composing: place motifs on a garment piece at a chosen size.

Three pieces carry embroidery on a kaftan:

- placket: the long strip down the front. Motifs stack from top to bottom.
- cuff: a band. Motifs run from left to right.
- pocket: a framed rectangle, with a monogram or motif in the middle and motifs in the corners.

A monogram can also be added to a design that already exists, such as a pocket
whose frame was left open for initials.
"""

from __future__ import annotations

from .grid import Grid, GridError

PIECES = ("placket", "pocket", "cuff")
BORDERS = ("none", "line", "double", "ladder")
BORDER_DEPTH = {"none": 0, "line": 1, "double": 3, "ladder": 3}
POSITIONS = ("auto", "centre", "top", "bottom")


def _cells(mm: float, cross_mm: float, what: str) -> int:
    count = int(mm / cross_mm + 0.5)
    if count < 3:
        raise GridError(f"{what} of {mm} mm is only {count} crosses at {cross_mm} mm a cross.")
    return count


def _rail(grid: Grid, style: str, colour: str, vertical: bool, at_start: bool) -> None:
    """Draw one border rail along a whole side."""
    depth = BORDER_DEPTH[style]
    length = grid.height if vertical else grid.width
    across = grid.width if vertical else grid.height
    for along in range(length):
        for step in range(depth):
            if style == "double" and step == 1:
                continue
            if style == "ladder" and step == 1 and along % 2:
                continue
            offset = step if at_start else across - 1 - step
            cell = (offset, along) if vertical else (along, offset)
            grid.cells[cell] = colour


def _spread(lengths: list[int], room: int, gap: int) -> list[int]:
    """Start positions that spread pieces of the given lengths evenly along `room` squares."""
    total = sum(lengths)
    spare = room - total
    if spare < gap * (len(lengths) - 1):
        raise GridError("The pieces do not fit along the length.")
    # Equal spaces between pieces and half a space at each end.
    step = spare / len(lengths)
    positions, cursor = [], step / 2
    for length in lengths:
        positions.append(int(cursor + 0.5))
        cursor += length + step
    return positions


def _how_many(motifs: list[Grid], along, room: int, gap: int, reserved: int) -> int:
    """How many motifs, taken in turn, fit along `room` squares after `reserved` squares are set aside."""
    count, used = 0, reserved
    while True:
        need = along(motifs[count % len(motifs)]) + (gap if used else 0)
        if used + need > room:
            return count
        used += need
        count += 1
        if count > 2000:
            raise GridError("Too many motifs; check the sizes.")


def _band(
    motifs: list[Grid], monogram: Grid | None, monogram_position: str,
    width: int, height: int, gap: int, border: str, border_colour: str,
    palette: dict[str, str], cross_mm: float, vertical: bool,
) -> Grid:
    grid = Grid(width, height, {}, dict(palette), cross_mm)
    depth = BORDER_DEPTH[border]
    if depth:
        _rail(grid, border, border_colour, vertical, True)
        _rail(grid, border, border_colour, vertical, False)
    inset = depth + 1 if depth else 0
    across_room = (width if vertical else height) - 2 * inset
    along_room = height if vertical else width
    along = (lambda g: g.height) if vertical else (lambda g: g.width)
    across = (lambda g: g.width) if vertical else (lambda g: g.height)
    side = "wide" if vertical else "tall"
    for piece in motifs + ([monogram] if monogram else []):
        if across(piece) > across_room:
            raise GridError(
                f"A piece {across(piece)} crosses {side} does not fit the {across_room} crosses left inside "
                f"the border. Widen the piece to at least {(across(piece) + 2 * inset) * cross_mm:g} mm, "
                "use a smaller cross, or choose a narrower border."
            )
    reserved = along(monogram) if monogram else 0
    count = _how_many(motifs, along, along_room, gap, reserved) if motifs else 0
    if motifs and count == 0 and not monogram:
        raise GridError("Not even one motif fits along the length. Lengthen the piece or use a smaller cross.")
    items = [motifs[i % len(motifs)] for i in range(count)]
    if monogram:
        if monogram_position == "top":
            items.insert(0, monogram)
        elif monogram_position == "bottom":
            items.append(monogram)
        else:
            items.insert(len(items) // 2, monogram)
    if not items:
        raise GridError("There is nothing to place. Give motifs, a monogram, or both.")
    starts = _spread([along(item) for item in items], along_room, gap)
    for item, start in zip(items, starts):
        offset = inset + (across_room - across(item)) // 2
        grid.paste(item, offset, start) if vertical else grid.paste(item, start, offset)
    grid.meta["placed"] = len(items)
    return grid


def _pocket(
    motifs: list[Grid], monogram: Grid | None, width: int, height: int,
    border: str, border_colour: str, palette: dict[str, str], cross_mm: float,
) -> Grid:
    grid = Grid(width, height, {}, dict(palette), cross_mm)
    depth = BORDER_DEPTH[border]
    if depth:
        for vertical in (True, False):
            _rail(grid, border, border_colour, vertical, True)
            _rail(grid, border, border_colour, vertical, False)
    inset = depth + 1 if depth else 0
    centre = monogram or (motifs[0] if motifs else None)
    corner = motifs[0] if monogram and motifs else (motifs[1] if len(motifs) > 1 else None)
    if centre is None:
        raise GridError("There is nothing to place. Give a motif, a monogram, or both.")
    room_w, room_h = width - 2 * inset, height - 2 * inset
    if centre.width > room_w or centre.height > room_h:
        raise GridError(
            f"The centre piece is {centre.width} x {centre.height} crosses but only {room_w} x {room_h} "
            "fit inside the border. Enlarge the pocket or use a smaller cross."
        )
    grid.paste(centre, (width - centre.width) // 2, (height - centre.height) // 2)
    placed = 1
    if corner is not None:
        spots = [
            (inset, inset),
            (width - inset - corner.width, inset),
            (inset, height - inset - corner.height),
            (width - inset - corner.width, height - inset - corner.height),
        ]
        if corner.width * 2 > room_w or corner.height * 2 > room_h:
            raise GridError("The corner motif is too large for four of them to fit. Enlarge the pocket.")
        for x, y in spots:
            if grid.clashes(corner, x, y, clearance=1):
                raise GridError(
                    "The corner motifs would touch the centre piece. Enlarge the pocket, "
                    "shrink the monogram, or leave the corner motif out."
                )
        for x, y in spots:
            grid.paste(corner, x, y)
            placed += 1
    grid.meta["placed"] = placed
    return grid


def compose(
    piece: str,
    motifs: list[Grid],
    width_mm: float | None,
    length_mm: float,
    cross_mm: float,
    gap: int = 2,
    border: str = "line",
    border_colour: str = "G",
    monogram: Grid | None = None,
    monogram_position: str = "centre",
    palette: dict[str, str] | None = None,
) -> Grid:
    """Build a new garment piece. Sizes are in millimetres; `gap` is in crosses."""
    if piece not in PIECES:
        raise GridError(f"piece must be one of {', '.join(PIECES)}, not {piece!r}.")
    if border not in BORDERS:
        raise GridError(f"border must be one of {', '.join(BORDERS)}, not {border!r}.")
    if monogram_position not in POSITIONS:
        raise GridError(f"monogram_position must be one of {', '.join(POSITIONS)}.")
    if gap < 0:
        raise GridError("gap cannot be negative.")
    motifs = [motif.cropped() for motif in motifs]
    monogram = monogram.cropped() if monogram else None
    palette = dict(palette or (motifs[0].palette if motifs else monogram.palette if monogram else {}))
    if border != "none" and border_colour not in palette:
        raise GridError(f"border_colour {border_colour!r} is not in the palette ({', '.join(palette)}).")
    length = _cells(length_mm, cross_mm, "A length")
    pieces = motifs + ([monogram] if monogram else [])
    if not pieces:
        raise GridError("There is nothing to place. Give motifs, a monogram, or both.")
    inset = BORDER_DEPTH[border] + 1 if border != "none" else 0

    if piece == "placket":
        width = _cells(width_mm, cross_mm, "A width") if width_mm else max(g.width for g in pieces) + 2 * inset
        grid = _band(motifs, monogram, monogram_position, width, length, gap, border, border_colour,
                     palette, cross_mm, vertical=True)
    elif piece == "cuff":
        # For a cuff, length runs around the wrist (left to right) and width is its depth.
        depth = _cells(width_mm, cross_mm, "A width") if width_mm else max(g.height for g in pieces) + 2 * inset
        grid = _band(motifs, monogram, monogram_position, length, depth, gap, border, border_colour,
                     palette, cross_mm, vertical=False)
    else:
        if not width_mm:
            raise GridError("A pocket needs both width_mm and length_mm.")
        grid = _pocket(motifs, monogram, _cells(width_mm, cross_mm, "A width"), length, border,
                       border_colour, palette, cross_mm)
    grid.meta.update({"kind": "design", "piece": piece})
    return grid


def add_monogram(
    base: Grid, monogram: Grid, position: str = "auto", offset: tuple[int, int] = (0, 0)
) -> Grid:
    """Place a monogram on an existing design without touching what is already there.

    "auto" centres it in the largest empty rectangle of the design, which is the open
    part of a frame. "centre" uses the middle of the whole design. `offset` then moves it
    by (columns, rows).
    """
    if position not in POSITIONS:
        raise GridError(f"monogram_position must be one of {', '.join(POSITIONS)}.")
    grid = base.copy()
    monogram = monogram.cropped()
    if position == "auto":
        rect = grid.largest_empty_rect(clearance=1)
        if rect is None:
            raise GridError("There is no empty space in this design for a monogram.")
    else:
        rect = (0, 0, grid.width, grid.height)
    left, top, right, bottom = rect
    room_w, room_h = right - left, bottom - top
    if position == "auto" and (monogram.width > room_w or monogram.height > room_h):
        raise GridError(
            f"The monogram is {monogram.width} x {monogram.height} crosses, but the largest empty space is "
            f"{room_w} x {room_h}. Make the letters at most "
            f"{min(room_h, room_w * monogram.height // max(monogram.width, 1)) * (grid.cross_mm or 0):g} mm tall "
            "or choose where it goes with monogram_position and offset."
        )
    x = left + (room_w - monogram.width) // 2 + offset[0]
    y = (top if position == "top" else bottom - monogram.height if position == "bottom"
         else top + (room_h - monogram.height) // 2) + offset[1]
    if x < 0 or y < 0 or x + monogram.width > grid.width or y + monogram.height > grid.height:
        raise GridError("The monogram would fall outside the design. Use a smaller offset or smaller letters.")
    hits = grid.clashes(monogram, x, y, clearance=1)
    if hits:
        raise GridError(
            f"The monogram would touch the existing embroidery at {len(hits)} squares, the first at "
            f"row {hits[0][1] + 1}, column {hits[0][0] + 1}. Move it with offset, shrink it, or use "
            "monogram_position \"auto\"."
        )
    grid.paste(monogram, x, y)
    grid.meta["monogram_at"] = [x, y]
    return grid
