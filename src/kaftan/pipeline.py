"""The seven jobs of the pipeline as plain functions.

The MCP server in server.py is a thin layer over these, so scripts and tests can do
everything an assistant can. Each function returns a dictionary of facts, in the
words a designer would use, and raises GridError with a message that says what to change.
"""

from __future__ import annotations

from pathlib import Path

from . import check as checker
from . import compose as composer
from . import dstio, preview
from .digitize import Settings, digitize, slice_rows, split_rows
from .grid import DEFAULT_PALETTE, Grid, GridError, check_palette
from .monogram import build_monogram
from .motifs import build_motif, problems_in, trims_in
from .workspace import Workspace, clean_name


def _describe(grid: Grid, cross_mm: float | None = None) -> dict:
    facts = {
        "squares": [grid.width, grid.height],
        "crosses": len(grid.cells),
        "threads": {letter: grid.palette[letter] for letter in grid.colours()},
        "crosses_per_thread": {letter: grid.count(letter) for letter in grid.colours()},
        "trims": trims_in(grid),
    }
    size = cross_mm or grid.cross_mm
    if size:
        facts["cross_mm"] = size
        facts["size_mm"] = list(grid.size_mm(size))
    return facts


# 1 ---------------------------------------------------------------------------

def generate_ornament(
    ws: Workspace,
    name: str,
    rows: list[str],
    symmetry: str = "quarter",
    colours: dict[str, str] | None = None,
    size: int | None = 9,
    style: str = "",
) -> tuple[dict, Grid | None]:
    """Check a motif written as letters, mirror it, and save it. Problems come back as a list."""
    key = clean_name(name, "motif name")
    palette = colours or DEFAULT_PALETTE
    found = problems_in(rows, symmetry, palette, size)
    if found:
        return {"ok": False, "saved": False, "problems": found,
                "next": "Correct the rows and call generate_ornament again."}, None
    grid = build_motif(rows, symmetry, palette, size, {"kind": "motif", "style": style, "written": rows})
    path = ws.save(grid, key, "motif")
    facts = {"ok": True, "saved": str(path), "name": key, "symmetry": symmetry, **_describe(grid),
             "rows": grid.rows()}
    return facts, grid


# 2 ---------------------------------------------------------------------------

def create_monogram(
    ws: Workspace,
    initials: str,
    font: str = "Georgia Bold",
    height_mm: float = 30.0,
    cross_mm: float = 2.0,
    colour: str = "G",
    colours: dict[str, str] | None = None,
    spacing: int = 1,
    coverage: float = 0.5,
    name: str | None = None,
) -> tuple[dict, Grid]:
    grid = build_monogram(initials, font, height_mm, cross_mm, colour, colours, spacing, coverage,
                          ws.fonts if ws.fonts.is_dir() else None)
    key = clean_name(name or f"monogram_{grid.meta['initials']}", "monogram name")
    path = ws.save(grid, key, "motif")
    facts = {"ok": True, "saved": str(path), "name": key, "initials": grid.meta["initials"],
             "font": grid.meta["font"], "capital_height_mm": round(grid.meta["letter_rows"] * cross_mm, 2),
             **_describe(grid), "rows": grid.rows()}
    if grid.meta["separate_pieces"] > len(grid.meta["initials"]):
        facts["note"] = (
            f"The letters fell into {grid.meta['separate_pieces']} separate pieces, so thin strokes were lost. "
            "Lower coverage (try 0.35), choose a bolder font, or make the letters taller."
        )
    return facts, grid


# 3 ---------------------------------------------------------------------------

def compose_kaftan(
    ws: Workspace,
    name: str,
    piece: str | None = None,
    motifs: list[str] | None = None,
    width_mm: float | None = None,
    length_mm: float | None = None,
    cross_mm: float | None = None,
    gap: int = 2,
    border: str = "line",
    border_colour: str = "G",
    monogram: str | None = None,
    monogram_position: str = "auto",
    monogram_offset: tuple[int, int] = (0, 0),
    base: str | None = None,
) -> tuple[dict, Grid]:
    """Make a garment piece from motifs, or add a monogram to an existing design (`base`)."""
    key = clean_name(name, "design name")
    mono = ws.load(monogram, ("motif",)) if monogram else None
    if base:
        if mono is None:
            raise GridError("With base, give the monogram to add to that design.")
        start = ws.load(base, ("design",))
        if cross_mm and start.cross_mm and abs(cross_mm - start.cross_mm) > 1e-6:
            raise GridError(
                f"{base} is drawn for a {start.cross_mm} mm cross. Leave cross_mm out, or change it when digitizing."
            )
        if mono.cross_mm and start.cross_mm and abs(mono.cross_mm - start.cross_mm) > 1e-6:
            raise GridError(
                f"The monogram was set for a {mono.cross_mm} mm cross but {base} uses {start.cross_mm} mm, "
                f"so its letters would come out a different height. Make it again with cross_mm={start.cross_mm}."
            )
        grid = composer.add_monogram(start, mono, monogram_position, tuple(monogram_offset))
        grid.meta.update({"kind": "design", "base": clean_name(base), "monogram": clean_name(monogram)})
    else:
        if piece is None or length_mm is None:
            raise GridError("Give piece and length_mm, or give base to add a monogram to an existing design.")
        grids = [ws.load(motif, ("motif",)) for motif in (motifs or [])]
        size = cross_mm or (mono.cross_mm if mono else None) or 2.0
        if mono is not None and mono.cross_mm and abs(mono.cross_mm - size) > 1e-6:
            raise GridError(
                f"The monogram was set for a {mono.cross_mm} mm cross but this piece uses {size} mm. "
                f"Make it again with cross_mm={size}."
            )
        palette: dict[str, str] = {}
        for item in grids + ([mono] if mono else []):
            for letter in item.colours():
                palette.setdefault(letter, item.palette[letter])
        if border != "none":
            palette.setdefault(border_colour, DEFAULT_PALETTE.get(border_colour, "gold"))
        ordered = {letter: palette[letter] for letter in DEFAULT_PALETTE if letter in palette}
        ordered.update(palette)
        position = "centre" if monogram_position == "auto" else monogram_position
        grid = composer.compose(piece, grids, width_mm, length_mm, size, gap, border, border_colour,
                                mono, position, check_palette(ordered))
        grid.meta.update({"motifs": [clean_name(m) for m in (motifs or [])]})
        if monogram:
            grid.meta["monogram"] = clean_name(monogram)
    path = ws.save(grid, key, "design")
    facts = {"ok": True, "saved": str(path), "name": key, **_describe(grid)}
    facts.update({k: v for k, v in grid.meta.items() if k in ("piece", "placed", "base", "monogram", "monogram_at")})
    return facts, grid


# 4 ---------------------------------------------------------------------------

def digitize_design(
    ws: Workspace,
    design: str,
    cross_mm: float | None = None,
    fabric: str = "default",
    passes: int | None = None,
    split_mm: float | None = None,
    name: str | None = None,
) -> dict:
    """Turn a saved design or motif into a DST file in out/, then check it."""
    grid = ws.load(design)
    preset = ws.fabric(fabric)
    size = cross_mm or grid.cross_mm or 2.0
    settings = Settings(
        cross_mm=size,
        passes=passes if passes is not None else int(preset.get("passes", 2)),
        tie_mm=float(preset.get("tie_mm", 0.7)),
        tie_repeats=int(preset.get("tie_repeats", 2)),
    )
    settings.validate()
    key = clean_name(name or design, "file name")
    parts = [(0, grid.height)]
    if split_mm:
        parts = split_rows(grid, int(split_mm / size))
    threads = [grid.palette[letter] for letter in grid.colours()]
    files = []
    for index, (first, after) in enumerate(parts, 1):
        part = slice_rows(grid, first, after) if len(parts) > 1 else grid
        if not part.cells:
            continue
        part_threads = [part.palette[letter] for letter in part.colours()]
        path = ws.out_path(f"{key}_part{index}" if len(parts) > 1 else key, "dst")
        plan = digitize(part, settings)
        dstio.write_plan(plan, part, path)
        ws.write_record(path, {
            "design": clean_name(design), "rows": [first, after] if len(parts) > 1 else None,
            "cross_mm": size, "passes": settings.passes, "fabric": fabric, "threads": part_threads,
        })
        report = checker.check_file(path, expected=_with_cross(part, size), passes=settings.passes)
        entry = {
            "file": str(path), "ok": report["ok"], "size_mm": report["size_mm"],
            "stitches": report["stitches"], "trims": report["trims"], "threads": part_threads,
            "rough_minutes": report["rough_minutes"], "problems": report["problems"],
            "warnings": report["warnings"],
        }
        if len(parts) > 1:
            entry["rows"] = [first + 1, after]
            entry["starts_mm_from_top"] = round(first * size, 1)
        files.append(entry)
    result = {
        "ok": all(entry["ok"] for entry in files),
        "design": clean_name(design),
        "cross_mm": size,
        "passes": settings.passes,
        "fabric": fabric,
        "fabric_advice": preset.get("advice", ""),
        "thread_order": threads,
        "files": files,
        "note": "DST files do not store thread colours; set them on the machine in thread_order. Not yet sewn.",
    }
    if len(parts) > 1:
        result["split"] = (
            f"Cut into {len(files)} pieces no longer than {split_mm:g} mm. Each piece is centred in its own "
            "file; starts_mm_from_top says where its top edge sits on the whole design, for re-hooping."
        )
    return result


def _with_cross(grid: Grid, cross_mm: float) -> Grid:
    copy = grid.copy()
    copy.cross_mm = cross_mm
    return copy


def _beside(ws: Workspace, machine_file: Path, extension: str) -> Path:
    """Where a picture or export of `machine_file` is written: always in out/.

    A file from another folder keeps that folder's name in front, so a preview of
    reference/knot_pocket.dst never replaces the preview of out/knot_pocket.dst.
    """
    stem = machine_file.stem
    if ws.out.resolve() not in machine_file.resolve().parents:
        stem = f"{machine_file.parent.name}_{stem}"
    return ws.out_path(stem, "x").with_suffix(f".{extension}")


# 5 ---------------------------------------------------------------------------

def check_design(
    ws: Workspace,
    file: str,
    design: str | None = None,
    cross_mm: float | None = None,
    hoop_mm: tuple[float, float] | None = None,
    hoop_margin_mm: float = 10.0,
) -> dict:
    """Read a machine file back and report on it; compare with its design when that is known."""
    path = ws.find_file(file)
    record = ws.read_record(path) or {}
    expected, passes = None, 2
    name = design or record.get("design")
    if name:
        try:
            expected = ws.load(name)
        except GridError:
            if design:
                raise
        if expected is not None:
            if not design and record.get("rows"):
                expected = slice_rows(expected, *record["rows"])
            expected = _with_cross(expected, cross_mm or record.get("cross_mm") or expected.cross_mm or 2.0)
            passes = int(record.get("passes", 2))
    report = checker.check_file(path, expected, cross_mm, passes, hoop_mm, hoop_margin_mm)
    report["compared_with_design"] = name if expected is not None else None
    if record.get("threads"):
        report["thread_order"] = record["threads"]
    if hoop_mm is None:
        report["hoop"] = "Not checked: give hoop_mm as [width, height] once the machine and hoop are known."
    return report


# 6 ---------------------------------------------------------------------------

def make_preview(
    ws: Workspace,
    file: str,
    px_per_mm: float | None = None,
    region_mm: tuple[float, float, float, float] | None = None,
) -> tuple[dict, bytes]:
    """Draw a picture from the machine file itself and save it beside the file."""
    path = ws.find_file(file)
    record = ws.read_record(path) or {}
    png, facts = preview.render_file(path, record.get("threads"), px_per_mm, region_mm)
    target = _beside(ws, path, "png" if not region_mm else "detail.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png)
    facts["saved"] = str(target)
    if not record.get("threads"):
        facts["note"] = "No record of thread colours for this file, so it is drawn gold first, then lavender."
    return facts, png


# 7 ---------------------------------------------------------------------------

def export(ws: Workspace, file: str, format: str = "dst") -> dict:
    """Write an already-digitized file in another machine format."""
    path = ws.find_file(file)
    extension = format.strip().lstrip(".").lower()
    if extension not in dstio.EXPORT_FORMATS:
        raise GridError(
            f"Cannot export {format!r}. Choose one of: "
            + ", ".join(f"{ext} ({maker})" for ext, maker in dstio.EXPORT_FORMATS.items()) + "."
        )
    record = ws.read_record(path) or {}
    target = _beside(ws, path, extension)
    if target.resolve() == path.resolve():
        return {"ok": True, "file": str(path), "format": extension,
                "note": "This is the DST the digitizer wrote; nothing needed converting."}
    dstio.convert(path, target, record.get("threads"))
    back = dstio.read_file(target)
    source = dstio.read_file(path)
    same = back.stitches == source.stitches
    result = {
        "ok": same, "file": str(target), "format": extension, "for": dstio.EXPORT_FORMATS[extension],
        "stitches": back.stitches, "stitches_in_source": source.stitches,
    }
    if not same:
        result["problem"] = "The exported file does not have the same number of stitches as the source. Do not sew it."
    return result


# -----------------------------------------------------------------------------

def import_file(ws: Workspace, path: Path, name: str, cross_mm: float | None = None,
                palette: dict[str, str] | None = None) -> tuple[dict, Grid]:
    """Rebuild the grid of an existing cross-stitch file and save it as a design."""
    data = dstio.read_file(Path(path))
    grid, _ = checker.recover_grid(data, cross_mm, palette)
    grid.meta = {"kind": "design", "recovered_from": Path(path).name}
    saved = ws.save(grid, name, "design")
    return {"ok": True, "saved": str(saved), "name": clean_name(name), **_describe(grid)}, grid


def library(ws: Workspace) -> dict:
    return {
        "motifs": ws.motif_names(),
        "designs": ws.design_names(),
        "machine_files": sorted(p.name for p in ws.out.glob("*.dst")) if ws.out.is_dir() else [],
        "fabrics": list(ws.fabrics()),
    }
