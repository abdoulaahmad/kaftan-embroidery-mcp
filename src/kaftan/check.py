"""Checking: read the finished machine file back and judge it as it will sew.

Nothing here trusts the digitizer. The grid is rebuilt from the stitches alone, so the
same checks work on a file made anywhere, and a file can be compared square by square
with the design it was made from.
"""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

from .dstio import ReadFile, read_file
from .grid import DEFAULT_PALETTE, Grid, GridError

DST_LIMIT = 121  # the longest move one DST record can hold, in tenths of a millimetre
LEG_A, LEG_B = 0, 1  # top-left to bottom-right, top-right to bottom-left


def _segments(data: ReadFile):
    """Every stitch as (block index, x1, y1, x2, y2)."""
    for index, block in enumerate(data.blocks):
        for run in block.runs:
            for (x1, y1), (x2, y2) in zip(run, run[1:]):
                yield index, x1, y1, x2, y2


def _guess_pitch(data: ReadFile) -> float:
    """The size of one cross, in tenths of a millimetre, measured from the stitches."""
    spans = Counter()
    for _, x1, y1, x2, y2 in _segments(data):
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        if dx >= 8 and abs(dx - dy) <= 1:
            spans[dx] += 1
            spans[dy] += 1
    if not spans:
        raise GridError(
            "No diagonal cross-stitch legs were found, so the cross size cannot be measured. "
            "This checker reads cross-stitch files; give cross_mm if you know it."
        )
    # Full legs are the longest common diagonal; half legs are shorter and rarer.
    common = max(spans.values())
    longest = max(span for span, count in spans.items() if count >= common * 0.2)
    near = {span: count for span, count in spans.items() if abs(span - longest) <= 1}
    return sum(span * count for span, count in near.items()) / sum(near.values())


def _index_axis(values: set[int], pitch: float) -> tuple[dict[int, int], float]:
    """Number the grid lines along one axis, and refine the pitch from them."""
    ordered = sorted(values)
    index = {ordered[0]: 0}
    for previous, current in zip(ordered, ordered[1:]):
        index[current] = index[previous] + max(1, int(math.floor((current - previous) / pitch + 0.5)))
    last = index[ordered[-1]]
    fitted = (ordered[-1] - ordered[0]) / last if last else pitch
    return index, fitted


def recover_grid(
    data: ReadFile,
    cross_mm: float | None = None,
    palette: dict[str, str] | None = None,
    order: list[str] | None = None,
) -> tuple[Grid, dict]:
    """Rebuild the grid from the stitches of a cross-stitch file.

    `order` names the palette letter of each thread, first sewn first; it defaults to
    the palette's own order. Returns the grid and a dictionary of leg counts:
    (column, row, leg) -> stitches.
    """
    pitch = cross_mm * 10 if cross_mm else _guess_pitch(data)
    low, high = pitch - 1.6, pitch + 1.6
    legs = [
        seg for seg in _segments(data)
        if low <= abs(seg[3] - seg[1]) <= high and low <= abs(seg[4] - seg[2]) <= high
    ]
    if not legs:
        raise GridError(
            f"No cross-stitch legs of about {pitch / 10:.2f} mm were found. "
            "Check cross_mm, or leave it out to have it measured."
        )
    xs = {x for seg in legs for x in (seg[1], seg[3])}
    ys = {y for seg in legs for y in (seg[2], seg[4])}
    if cross_mm:
        x0, y0 = min(xs), min(ys)
        column = {x: int(math.floor((x - x0) / pitch + 0.5)) for x in xs}
        row = {y: int(math.floor((y - y0) / pitch + 0.5)) for y in ys}
        fitted = pitch
    else:
        # Two rounds: number the lines, refit the pitch, number them again.
        column, fit_x = _index_axis(xs, pitch)
        row, fit_y = _index_axis(ys, pitch)
        fitted = (fit_x + fit_y) / 2
        column, _ = _index_axis(xs, fitted)
        row, _ = _index_axis(ys, fitted)

    used_palette = dict(palette or DEFAULT_PALETTE)
    letters = list(order) if order else list(used_palette)
    counts: Counter = Counter()
    owner: dict[tuple[int, int], int] = {}
    off_grid = 0
    for block, x1, y1, x2, y2 in legs:
        c1, r1, c2, r2 = column[x1], row[y1], column[x2], row[y2]
        if abs(c2 - c1) != 1 or abs(r2 - r1) != 1:
            off_grid += 1
            continue
        cell = (min(c1, c2), min(r1, r2))
        leg = LEG_A if (c2 - c1) * (r2 - r1) > 0 else LEG_B
        counts[(cell[0], cell[1], leg)] += 1
        owner.setdefault(cell, block)
    for extra in range(len(letters), max(owner.values(), default=0) + 1):
        letter = next(ch for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if ch not in used_palette)
        used_palette[letter] = ["silver", "navy", "red", "green", "blue", "teal"][extra % 6]
        letters.append(letter)
    cells = {cell: letters[block] for cell, block in owner.items()}
    grid = Grid(
        max(column.values()), max(row.values()), cells, used_palette, round(fitted / 10, 3),
        {"off_grid_legs": off_grid},
    )
    return grid, dict(counts)


def check_file(
    path: Path,
    expected: Grid | None = None,
    cross_mm: float | None = None,
    passes: int = 2,
    hoop_mm: tuple[float, float] | None = None,
    hoop_margin_mm: float = 10.0,
    stitches_per_minute: int = 600,
    seconds_per_trim: float = 8.0,
) -> dict:
    """Read a machine file back and report on it. `ok` is False if any problem was found."""
    data = read_file(Path(path))
    problems: list[str] = []
    warnings: list[str] = []

    points = [p for block in data.blocks for run in block.runs for p in run]
    left, right = min(p[0] for p in points), max(p[0] for p in points)
    top, bottom = min(p[1] for p in points), max(p[1] for p in points)
    width_mm, height_mm = (right - left) / 10, (bottom - top) / 10

    lengths = [math.hypot(x2 - x1, y2 - y1) / 10 for _, x1, y1, x2, y2 in _segments(data)]
    zero = sum(1 for length in lengths if length == 0)
    real = [length for length in lengths if length > 0]

    cross = cross_mm or (expected.cross_mm if expected else None)
    grid, counts = recover_grid(
        data, cross, expected.palette if expected else None, expected.colours() if expected else None
    )
    cross = grid.cross_mm
    leg_mm = cross * math.sqrt(2)

    longest = max(real) if real else 0.0
    if longest > leg_mm * 1.15:
        problems.append(
            f"The longest stitch is {longest:.2f} mm, but a leg of a {cross:.2f} mm cross is "
            f"{leg_mm:.2f} mm. Something is sewn across open fabric."
        )
    if longest * 10 > DST_LIMIT:
        problems.append(f"A stitch of {longest:.1f} mm is longer than a DST file can hold (12.1 mm).")
    short = sum(1 for length in real if length < 0.3)
    if short:
        problems.append(f"{short} stitches are shorter than 0.3 mm, which can cut the fabric or break thread.")
    if zero:
        warnings.append(f"{zero} stitches do not move the needle (zero length).")

    # Every cross must have both legs, each sewn at least `passes` times.
    present = {(c, r) for (c, r, _leg) in counts}
    thin = []
    for (c, r) in sorted(present, key=lambda cell: (cell[1], cell[0])):
        a, b = counts.get((c, r, LEG_A), 0), counts.get((c, r, LEG_B), 0)
        if a < passes or b < passes:
            thin.append((c, r, a, b))
    if thin:
        shown = ", ".join(f"row {r + 1} column {c + 1} ({a}+{b})" for c, r, a, b in thin[:8])
        problems.append(
            f"{len(thin)} crosses have a leg sewn fewer than {passes} times: {shown}"
            + (" and more." if len(thin) > 8 else ".")
        )
    if grid.meta.get("off_grid_legs"):
        problems.append(f"{grid.meta['off_grid_legs']} leg-length stitches do not lie on the grid.")

    compared = None
    if expected is not None:
        want = expected.cropped()
        missing = sorted(set(want.cells) - set(grid.cells), key=lambda cell: (cell[1], cell[0]))
        extra = sorted(set(grid.cells) - set(want.cells), key=lambda cell: (cell[1], cell[0]))
        wrong = sorted(
            (cell for cell in set(want.cells) & set(grid.cells) if want.cells[cell] != grid.cells[cell]),
            key=lambda cell: (cell[1], cell[0]),
        )
        compared = {"crosses_expected": len(want.cells), "missing": len(missing), "extra": len(extra),
                    "wrong_colour": len(wrong)}
        for label, cells in (("are missing", missing), ("should not be there", extra),
                             ("are in the wrong thread", wrong)):
            if cells:
                shown = ", ".join(f"row {r + 1} column {c + 1}" for c, r in cells[:8])
                problems.append(f"{len(cells)} crosses {label}: {shown}" + (" and more." if len(cells) > 8 else "."))

    hoop = None
    if hoop_mm:
        usable = (hoop_mm[0] - 2 * hoop_margin_mm, hoop_mm[1] - 2 * hoop_margin_mm)
        upright = width_mm <= usable[0] and height_mm <= usable[1]
        turned = width_mm <= usable[1] and height_mm <= usable[0]
        hoop = {
            "hoop_mm": list(hoop_mm),
            "margin_mm": hoop_margin_mm,
            "fits": upright or turned,
            "needs_quarter_turn": turned and not upright,
        }
        if not (upright or turned):
            short_side, long_side = sorted((width_mm, height_mm))
            room_short, room_long = sorted(usable)
            if room_short <= 0 or short_side > room_long:
                # Cutting a piece across its length never makes it narrower.
                advice = (" It is too wide for this hoop whichever way it is turned: "
                          "use a smaller cross or a larger hoop.")
            else:
                room = room_long if short_side <= room_short else room_short
                advice = f" Split along its length it would need {math.ceil(long_side / room)} pieces."
            problems.append(
                f"The design is {width_mm:.0f} x {height_mm:.0f} mm and does not fit a "
                f"{hoop_mm[0]:.0f} x {hoop_mm[1]:.0f} mm hoop with a {hoop_margin_mm:.0f} mm margin." + advice
            )

    minutes = data.stitches / stitches_per_minute + (data.trims + data.colour_changes) * seconds_per_trim / 60
    report = {
        "file": str(data.path),
        "ok": not problems,
        "size_mm": [round(width_mm, 1), round(height_mm, 1)],
        "cross_mm": cross,
        "grid": [grid.width, grid.height],
        "crosses": len(grid.cells),
        "stitches": data.stitches,
        "trims": data.trims,
        "colour_changes": data.colour_changes,
        "threads": len(data.blocks),
        "stitch_mm": {
            "shortest": round(min(real), 2) if real else 0,
            "longest": round(longest, 2),
            "leg": round(leg_mm, 2),
        },
        "rough_minutes": round(minutes, 1),
        "rough_minutes_basis": f"{stitches_per_minute} stitches a minute, {seconds_per_trim:.0f} s per trim or thread change; a guess until timed on the machine",
        "problems": problems,
        "warnings": warnings,
    }
    if compared:
        report["against_design"] = compared
    if hoop:
        report["hoop"] = hoop
    return report
