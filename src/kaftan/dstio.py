"""Reading and writing machine files with pystitch."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pystitch
from pystitch import EmbConstant as C
from pystitch import EmbPattern, EmbThread

from .digitize import Point, StitchPlan
from .grid import Grid, GridError, thread_hex

# Formats pystitch can write that embroidery machines read.
EXPORT_FORMATS = {
    "dst": "Tajima",
    "pes": "Brother / Baby Lock",
    "pec": "Brother (older)",
    "jef": "Janome",
    "exp": "Melco / Bernina",
    "vp3": "Husqvarna Viking / Pfaff",
    "xxx": "Singer",
    "u01": "Barudan",
}


@dataclass
class ReadBlock:
    runs: list[list[Point]] = field(default_factory=list)


@dataclass
class ReadFile:
    """A machine file as it will sew: thread blocks, each a list of unbroken runs."""

    path: Path
    blocks: list[ReadBlock]
    stitches: int
    trims: int
    colour_changes: int
    jumps: int
    name: str | None = None


def to_pattern(plan: StitchPlan, grid: Grid, name: str) -> EmbPattern:
    pattern = EmbPattern()
    pattern.metadata("name", name[:16])
    for block_index, block in enumerate(plan.blocks):
        thread = EmbThread()
        thread.set(thread_hex(grid.palette[block.colour]))
        thread.description = grid.palette[block.colour]
        pattern.add_thread(thread)
        if block_index:
            pattern.color_change()
        for run_index, run in enumerate(block.runs):
            if run_index:
                pattern.trim()
            pattern.add_stitch_absolute(C.JUMP, run[0][0], run[0][1])
            for x, y in run:
                pattern.add_stitch_absolute(C.STITCH, x, y)
    pattern.end()
    return pattern


def write_plan(plan: StitchPlan, grid: Grid, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pystitch.write(to_pattern(plan, grid, path.stem), str(path))
    return path


def read_file(path: Path) -> ReadFile:
    path = Path(path)
    if not path.is_file():
        raise GridError(f"There is no file at {path}.")
    pattern = pystitch.read(str(path))
    if pattern is None or not pattern.stitches:
        raise GridError(f"{path.name} could not be read as an embroidery file, or it has no stitches.")
    blocks = [ReadBlock()]
    run: list[Point] = []
    stitches = trims = changes = jumps = 0

    def close_run() -> None:
        nonlocal run
        if len(run) > 0:
            blocks[-1].runs.append(run)
        run = []

    for x, y, command in pattern.stitches:
        command &= C.COMMAND_MASK
        if command == C.STITCH:
            run.append((int(round(x)), int(round(y))))
            stitches += 1
        elif command == C.JUMP:
            jumps += 1
            close_run()
        elif command == C.TRIM:
            trims += 1
            close_run()
        elif command in (C.COLOR_CHANGE, C.STOP):
            changes += 1
            close_run()
            blocks.append(ReadBlock())
        elif command == C.END:
            break
    close_run()
    blocks = [block for block in blocks if block.runs]
    name = pattern.extras.get("name") if isinstance(pattern.extras, dict) else None
    return ReadFile(path, blocks, stitches, trims, changes, jumps, name)


def convert(source: Path, target: Path, colours: list[str] | None = None) -> Path:
    """Write the stitches of `source` in the format named by `target`'s extension."""
    source, target = Path(source), Path(target)
    extension = target.suffix.lstrip(".").lower()
    if extension not in EXPORT_FORMATS:
        raise GridError(
            f"Cannot export .{extension}. Choose one of: " + ", ".join(sorted(EXPORT_FORMATS)) + "."
        )
    pattern = pystitch.read(str(source))
    if pattern is None or not pattern.stitches:
        raise GridError(f"{source.name} could not be read as an embroidery file.")
    if colours:
        pattern.threadlist = []
        for colour in colours:
            thread = EmbThread()
            thread.set(thread_hex(colour))
            thread.description = colour
            pattern.add_thread(thread)
    target.parent.mkdir(parents=True, exist_ok=True)
    pystitch.write(pattern, str(target))
    return target
