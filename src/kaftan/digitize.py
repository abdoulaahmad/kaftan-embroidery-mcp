"""Digitizing: decide where every stitch goes.

One square of the grid is one cross: two diagonal legs between its corners. For each
group of touching squares of one colour the needle makes a single closed tour:

- It walks along the legs, corner to corner. Every leg is sewn going out and again
  coming back, so each leg carries at least two stitches.
- The legs of a cross that slope one way never share a corner with the legs that slope
  the other way, so the tour sometimes has to cross over. It does that through the
  middle of a cross, where the two legs meet: half a leg in, half a leg out. Those
  half stitches lie on legs and are covered by the full stitches sewn over them.
- Nothing travels over bare fabric. Between groups the thread is tied off, trimmed
  and tied in again.

Coordinates are in tenths of a millimetre, the unit of the DST format, with the
design centred on (0, 0) and y growing downwards.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .grid import Cell, Grid, GridError

Point = tuple[int, int]
Node = tuple[int, int]  # doubled grid coordinates: corners are even, cross centres are odd

MIN_CROSS_MM = 1.0
MAX_CROSS_MM = 6.0


@dataclass
class Settings:
    cross_mm: float = 2.0
    passes: int = 2  # stitches on every leg; even, because each leg is sewn out and back
    tie_mm: float = 0.7  # length of the small locking stitches at the start and end of a run
    tie_repeats: int = 2  # back-and-forth pairs in each lock

    def validate(self) -> None:
        if not (MIN_CROSS_MM <= self.cross_mm <= MAX_CROSS_MM):
            raise GridError(
                f"cross_mm is {self.cross_mm}; it must be between {MIN_CROSS_MM} and {MAX_CROSS_MM} mm."
            )
        if self.passes < 2 or self.passes % 2:
            raise GridError(f"passes is {self.passes}; it must be an even number, 2 or more.")
        if not (0.3 <= self.tie_mm <= self.cross_mm):
            raise GridError(f"tie_mm is {self.tie_mm}; it must be between 0.3 mm and the cross size.")
        if not (1 <= self.tie_repeats <= 4):
            raise GridError(f"tie_repeats is {self.tie_repeats}; it must be between 1 and 4.")


@dataclass
class Block:
    """Everything sewn in one thread."""

    colour: str  # palette letter
    runs: list[list[Point]] = field(default_factory=list)  # a trim separates one run from the next


@dataclass
class StitchPlan:
    blocks: list[Block]
    settings: Settings
    width_cells: int
    height_cells: int
    switches: int = 0

    @property
    def stitches(self) -> int:
        return sum(len(run) for block in self.blocks for run in block.runs)

    @property
    def trims(self) -> int:
        return sum(max(len(block.runs) - 1, 0) for block in self.blocks)


def _round(value: float) -> int:
    return int(math.floor(value + 0.5))


class Mapper:
    """Turns grid positions into machine coordinates, the same way every time."""

    def __init__(self, width: int, height: int, cross_mm: float):
        self.half_step = cross_mm * 10 / 2  # tenths of a millimetre per half square
        self.width, self.height = width, height

    def point(self, node: Node) -> Point:
        return (
            _round((node[0] - self.width) * self.half_step),
            _round((node[1] - self.height) * self.half_step),
        )


class _Sets:
    """Union-find."""

    def __init__(self) -> None:
        self.parent: dict = {}

    def find(self, item):
        parent = self.parent.setdefault(item, item)
        if parent == item:
            return item
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a, b) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        self.parent[rb] = ra
        return True


def _legs(cell: Cell) -> tuple[tuple[Node, Node], tuple[Node, Node]]:
    x, y = cell
    return (
        ((2 * x, 2 * y), (2 * x + 2, 2 * y + 2)),  # top-left to bottom-right
        ((2 * x + 2, 2 * y), (2 * x, 2 * y + 2)),  # top-right to bottom-left
    )


class _Group:
    """One group of touching squares, ready to be toured."""

    def __init__(self, cells: list[Cell]):
        self.cells = cells
        self.moves: dict[Node, list[tuple]] = {}
        self.sets = _Sets()
        leg_id = 0
        for cell in cells:
            for a, b in _legs(cell):
                self.moves.setdefault(a, []).append(("leg", b, leg_id))
                self.moves.setdefault(b, []).append(("leg", a, leg_id))
                self.sets.union(a, b)
                leg_id += 1
        self.leg_count = leg_id
        # Join the sets of corners with as few cross-overs as possible: a spanning tree.
        joined = _Sets()
        self.switches = 0
        for cell in cells:
            (a, _), (b, _) = _legs(cell)
            set_a, set_b = self.sets.find(a), self.sets.find(b)
            if joined.union(set_a, set_b):
                centre = (2 * cell[0] + 1, 2 * cell[1] + 1)
                self.moves[a].append(("switch", centre, b, set_b))
                self.moves[b].append(("switch", centre, a, set_a))
                self.switches += 1
        self.corners = list(self.moves)

    def tour(self, start: Node, passes: int) -> list[Node]:
        """A closed walk from `start` that sews every leg `passes` times."""
        path = [start]
        done_legs: set[int] = set()
        entered = {self.sets.find(start)}
        stack: list[list] = [[start, 0, None]]  # node, next move to try, the way back
        while stack:
            top = stack[-1]
            node, moves = top[0], self.moves[top[0]]
            advanced = False
            while top[1] < len(moves):
                move = moves[top[1]]
                top[1] += 1
                if move[0] == "leg":
                    _, other, leg = move
                    if leg in done_legs:
                        continue
                    done_legs.add(leg)
                    for step in range(passes - 1):
                        path.append(other if step % 2 == 0 else node)
                    stack.append([other, 0, [node]])
                else:
                    _, centre, target, target_set = move
                    if target_set in entered:
                        continue
                    entered.add(target_set)
                    path.extend((centre, target))
                    stack.append([target, 0, [centre, node]])
                advanced = True
                break
            if not advanced:
                stack.pop()
                if top[2]:
                    path.extend(top[2])
        if len(done_legs) != self.leg_count:  # cannot happen for touching squares; guards the invariant
            raise RuntimeError("The tour missed some legs.")
        return path


def _tie(point: Point, towards: Point, settings: Settings) -> Point:
    """The far end of a locking stitch that starts at `point` and lies along the leg to `towards`."""
    dx, dy = towards[0] - point[0], towards[1] - point[1]
    length = math.hypot(dx, dy) or 1.0
    reach = min(settings.tie_mm * 10, length * 0.6)
    tie = (point[0] + _round(dx / length * reach), point[1] + _round(dy / length * reach))
    return tie if tie != point else towards


def _run(group: _Group, start: Node, mapper: Mapper, settings: Settings) -> list[Point]:
    nodes = group.tour(start, settings.passes)
    points = [mapper.point(node) for node in nodes]
    if len(points) < 2:
        return points
    first, last = points[0], points[-1]
    lock_in = _tie(first, points[1], settings)
    # Lock off along a different leg where there is one, so the needle does not keep hitting one line.
    neighbours = [mapper.point(move[1]) for move in group.moves[nodes[-1]] if move[0] == "leg"]
    away = [p for p in neighbours if p != points[1]] or [points[-2]]
    lock_out = _tie(last, away[0], settings)
    head: list[Point] = [first]
    tail: list[Point] = []
    for _ in range(settings.tie_repeats):
        head += [lock_in, first]
        tail += [lock_out, last]
    return head + points[1:] + tail


def digitize(grid: Grid, settings: Settings | None = None) -> StitchPlan:
    """Turn a grid into stitches. Colours sew in palette order."""
    settings = settings or Settings(cross_mm=grid.cross_mm or 2.0)
    settings.validate()
    if not grid.cells:
        raise GridError("The grid is empty; there is nothing to sew.")
    mapper = Mapper(grid.width, grid.height, settings.cross_mm)
    blocks: list[Block] = []
    switches = 0
    needle: Point = (0, 0)  # machines start at the centre of the design
    for colour in grid.colours():
        groups = [_Group(cells) for cells in grid.components(colour)]
        block = Block(colour)
        while groups:
            best = None
            for index, group in enumerate(groups):
                for corner in group.corners:
                    x, y = mapper.point(corner)
                    distance = (x - needle[0]) ** 2 + (y - needle[1]) ** 2
                    if best is None or distance < best[0]:
                        best = (distance, index, corner)
            _, index, corner = best
            group = groups.pop(index)
            run = _run(group, corner, mapper, settings)
            block.runs.append(run)
            switches += group.switches
            needle = run[-1]
        blocks.append(block)
    return StitchPlan(blocks, settings, grid.width, grid.height, switches)


def split_rows(grid: Grid, max_cells: int, search: int | None = None) -> list[tuple[int, int]]:
    """Cut a grid across its length into pieces no longer than `max_cells` rows.

    Each cut is made at the emptiest row within reach of the limit, so that it falls
    between motifs where it can. Returns (first row, row after last) for each piece.
    """
    if max_cells < 4:
        raise GridError("The pieces would be too short to sew. Use a longer limit or a smaller cross.")
    search = search if search is not None else max(2, max_cells // 4)
    per_row = [0] * grid.height
    for (_, y) in grid.cells:
        per_row[y] += 1
    pieces, start = [], 0
    while grid.height - start > max_cells:
        limit = start + max_cells
        candidates = range(max(start + 1, limit - search), limit + 1)
        # A cut at row r separates row r-1 from row r; prefer one that lands in a gap.
        cut = min(candidates, key=lambda r: (per_row[r - 1] + per_row[r], limit - r))
        pieces.append((start, cut))
        start = cut
    pieces.append((start, grid.height))
    return pieces


def slice_rows(grid: Grid, first: int, after: int) -> Grid:
    cells = {(x, y - first): v for (x, y), v in grid.cells.items() if first <= y < after}
    return Grid(grid.width, after - first, cells, dict(grid.palette), grid.cross_mm, dict(grid.meta))
