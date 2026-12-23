"""The MCP server: seven tools, one for each job in the pipeline.

Run it with `kaftan-embroidery-mcp` or `python -m kaftan.server`. It speaks MCP over
stdin and stdout, so nothing here may print to stdout.
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import Image, MCPServer

from . import __version__, pipeline, preview
from .grid import GridError
from .workspace import Workspace

ws = Workspace()


def _instructions() -> str:
    try:
        have = pipeline.library(ws)
    except Exception:  # a broken workspace must not stop the server from starting
        have = {"motifs": [], "designs": [], "fabrics": []}
    return (
        "This server turns kaftan ornament into cross-stitch embroidery files (DST) for a machine.\n"
        "Every design is a grid: one filled square is one cross-stitch. The usual order is:\n"
        "1. generate_ornament (you write the motif as rows of letters) or create_monogram (customer initials)\n"
        "2. compose_kaftan (place motifs on a placket, pocket or cuff, or add a monogram to an existing design)\n"
        "3. digitize (writes the DST and checks it)\n"
        "4. check_design (add hoop_mm once the hoop is known), then preview\n"
        "5. export (only if the machine needs a format other than DST)\n"
        "Show the person the preview before they sew, and say plainly that a file has not been sewn yet: "
        "the first sewing of any design should be on scrap fabric with backing.\n"
        f"Motifs saved now: {', '.join(have['motifs']) or 'none'}.\n"
        f"Designs saved now: {', '.join(have['designs']) or 'none'}.\n"
        f"Fabric settings: {', '.join(have['fabrics']) or 'default'} (kept in fabrics.json; starting points, not yet sewn).\n"
        f"Everything is saved in the folder {ws.root} (the KAFTAN_WORKSPACE setting names another folder)."
    )


server = MCPServer(
    "kaftan-embroidery",
    title="Kaftan embroidery pipeline",
    instructions=_instructions(),
    version=__version__,
    log_level="WARNING",
)


def _text(facts: dict) -> str:
    return json.dumps(facts, indent=1, ensure_ascii=False)


def _failed(error: Exception) -> str:
    return _text({"ok": False, "problem": str(error)})


@server.tool(structured_output=False)
def generate_ornament(
    name: str,
    rows: list[str],
    symmetry: str = "quarter",
    colours: dict[str, str] | None = None,
    size: int | None = 9,
    style: str = "",
) -> Any:
    """Save a new ornament motif that you design as a small grid of letters.

    You are the designer: write the motif yourself, then call this tool. It checks the
    grid, mirrors it so the symmetry is exact, saves it under `name`, and returns the
    finished motif as text and as a picture. If the grid has problems, nothing is saved
    and each problem is listed with its row and column: correct the rows and call again.

    How to write `rows`: one string per row, one character per square. Use a capital
    letter for a thread ("G" gold, "L" lavender unless `colours` says otherwise) and "."
    for an empty square. Every row must be the same length.

    symmetry:
    - "quarter" (default): write only the top-left quarter, `size` x `size` squares
      (9 x 9 unless you change `size`). The last row and the last column are the middle
      of the motif and are not repeated, so 9 x 9 becomes 17 x 17.
    - "half": write the left half, `size` squares wide, any height. The last column is the middle.
    - "full": write the whole motif; give size=null.

    Rules the checker enforces: the right size, only letters from `colours`, and no
    square floating on its own (every square must touch another, at least at a corner).
    Good practice it does not enforce: keep each thread in as few separate groups as
    you can, because every extra group costs a trim; the result reports `trims`.

    colours maps each letter to a thread: a name (gold, lavender, white, cream, silver,
    black, navy, blue, teal, green, red, maroon, pink, purple, brown) or a hex value
    such as "#B8892D". Threads sew in the order given. `style` is a note to keep with
    the motif, such as "geometric star".

    Example, a small diamond: rows=["..G", ".GL", "GLL"], symmetry="quarter", size=3.
    """
    try:
        facts, grid = pipeline.generate_ornament(ws, name, rows, symmetry, colours, size, style)
    except GridError as error:
        return _failed(error)
    if grid is None:
        return _text(facts)
    return [_text(facts), Image(data=preview.render_grid(grid), format="png")]


@server.tool(structured_output=False)
def create_monogram(
    initials: str,
    font: str = "Georgia Bold",
    height_mm: float = 30.0,
    cross_mm: float = 2.0,
    colour: str = "G",
    spacing: int = 1,
    coverage: float = 0.5,
    name: str | None = None,
) -> Any:
    """Set customer initials from a real font and save them as a motif.

    The letter shapes come from a font file on this computer, not from a drawing, so
    they are never distorted. Each letter is laid over the grid and a square becomes a
    cross when the letter covers at least `coverage` of it.

    initials: up to 6 characters, such as "AB".
    font: a font name such as "Georgia Bold", "Times New Roman Bold" or "Arial Black",
      or the full path to a .ttf or .otf file. Bold faces survive best as crosses. If the
      name is not found, the reply lists close matches.
    height_mm: height of a capital letter. It must be at least 7 crosses tall.
    cross_mm: size of one cross. Use the same value as the design the monogram will go on.
    colour: palette letter for the thread, "G" (gold) or "L" (lavender).
    spacing: empty squares between letters.
    coverage: lower it (about 0.35) if thin strokes vanish, raise it (about 0.65) if letters look heavy.
    name: what to save it as; defaults to "monogram_" plus the initials.

    Returns the monogram as text and as a picture. Place it with compose_kaftan.
    """
    try:
        facts, grid = pipeline.create_monogram(
            ws, initials, font, height_mm, cross_mm, colour, None, spacing, coverage, name
        )
    except GridError as error:
        return _failed(error)
    return [_text(facts), Image(data=preview.render_grid(grid), format="png")]


@server.tool(structured_output=False)
def compose_kaftan(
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
    monogram_offset: list[int] | None = None,
    base: str | None = None,
) -> Any:
    """Place motifs on a garment piece and save the result as a design named `name`.

    There are two ways to use it.

    A. Build a new piece. Give `piece`, `motifs` and sizes:
    - piece="placket": the long strip down the front. Motifs stack from top to bottom,
      repeating in the order given until the length is full. length_mm is required;
      width_mm defaults to the widest motif plus the border.
    - piece="cuff": a band. Motifs run from left to right. length_mm is the distance
      around; width_mm is the depth of the band.
    - piece="pocket": a framed rectangle; width_mm and length_mm are both required.
      With a monogram, the monogram sits in the middle and the first motif fills the
      four corners. Without one, the first motif sits in the middle and a second, if
      given, fills the corners.
    cross_mm is the size of one cross (default 2.0; 1.34 gives a finer look and about
    twice the stitches). gap is the least number of empty squares between motifs.
    border is "none", "line", "double" or "ladder", sewn in border_colour.

    B. Add a monogram to a design that already exists. Give `base` (the design) and
    `monogram` (a name from create_monogram). monogram_position "auto" centres the
    initials in the largest empty space of the design, such as the open part of a
    pocket frame; "centre", "top" and "bottom" use the whole design. monogram_offset
    [columns, rows] then nudges it. The monogram never overwrites existing embroidery:
    if it would touch, the reply says so and nothing is saved.

    `motifs` and `monogram` are names of saved motifs (built-in or made with
    generate_ornament and create_monogram). An unknown name gets a reply listing what exists.

    Returns the size, cross count and trims, and a picture of the design.
    """
    try:
        facts, grid = pipeline.compose_kaftan(
            ws, name, piece, motifs, width_mm, length_mm, cross_mm, gap, border, border_colour,
            monogram, monogram_position, tuple(monogram_offset or (0, 0)), base,
        )
    except GridError as error:
        return _failed(error)
    return [_text(facts), Image(data=preview.render_grid(grid), format="png")]


@server.tool(structured_output=False)
def digitize(
    design: str,
    cross_mm: float | None = None,
    fabric: str = "default",
    passes: int | None = None,
    split_mm: float | None = None,
    name: str | None = None,
) -> Any:
    """Turn a saved design (or a single motif) into stitches and write the DST file.

    Every cross gets two diagonal legs, each sewn at least twice. Thread never crosses
    bare fabric: it travels hidden along the stitches, and is tied off and trimmed
    between separate groups. The file is read back and checked before this returns.

    design: name of a saved design or motif.
    cross_mm: size of one cross; defaults to the size the design was composed for.
      Changing it resizes the whole piece.
    fabric: a setting from fabrics.json ("default", "light", "heavy" unless edited).
      These are starting points until a test sew confirms them.
    passes: stitches on every leg, an even number; overrides the fabric setting.
      2 is normal, 4 is heavier.
    split_mm: if the piece is longer than the hoop can sew, give the longest length
      the hoop allows and the piece is cut across into several files, at gaps between
      motifs where possible.
    name: file name to use in out/; defaults to the design name.

    Returns each file written with its size, stitches, trims and any problems, and the
    thread order to set on the machine (DST stores no colours).
    """
    try:
        return _text(pipeline.digitize_design(ws, design, cross_mm, fabric, passes, split_mm, name))
    except GridError as error:
        return _failed(error)


@server.tool(structured_output=False)
def check_design(
    file: str,
    design: str | None = None,
    cross_mm: float | None = None,
    hoop_mm: list[float] | None = None,
    hoop_margin_mm: float = 10.0,
) -> Any:
    """Read a finished machine file back and report whether it is fit to sew.

    Reports size, stitch count, trims, thread changes and stitch lengths, and rebuilds
    the grid from the stitches to confirm that every cross has both legs sewn enough
    times. If the file came from `digitize`, it is also compared square by square with
    its design: missing crosses, extra crosses and wrong threads are listed.

    file: a name in out/ (with or without ".dst") or a full path to any cross-stitch DST.
    design: compare against this design instead of the one on record.
    cross_mm: the cross size, if the file was made elsewhere and you know it; otherwise it is measured.
    hoop_mm: [width, height] of the hoop's sewing field. When given, the reply says
      whether the piece fits, whether it needs a quarter turn, and how many pieces a
      split would need. hoop_margin_mm is the clearance kept on every side.

    `ok` is false if anything in `problems` must be fixed before sewing. `rough_minutes`
    is an estimate only.
    """
    try:
        hoop = (float(hoop_mm[0]), float(hoop_mm[1])) if hoop_mm else None
        return _text(pipeline.check_design(ws, file, design, cross_mm, hoop, hoop_margin_mm))
    except (GridError, IndexError) as error:
        return _failed(error)


@server.tool(name="preview", structured_output=False)
def preview_file(
    file: str,
    px_per_mm: float | None = None,
    region_mm: list[float] | None = None,
) -> Any:
    """Draw a picture of a finished machine file, from the stitches in the file itself.

    This shows what the machine has been told to sew, so it is the picture to look at
    before sewing. The picture is returned and also saved beside the file as a PNG.

    file: a name in out/ (with or without ".dst") or a full path.
    px_per_mm: detail of the picture; leave it out for a sensible whole-piece view.
    region_mm: [left, top, width, height] in millimetres from the design's top-left
      corner, for a close look at part of a long strip, for example [0, 150, 46, 80].
    """
    try:
        region = tuple(float(v) for v in region_mm) if region_mm else None
        if region is not None and len(region) != 4:
            raise GridError("region_mm needs four numbers: left, top, width, height.")
        facts, png = pipeline.make_preview(ws, file, px_per_mm, region)
    except GridError as error:
        return _failed(error)
    return [_text(facts), Image(data=png, format="png")]


@server.tool(structured_output=False)
def export(file: str, format: str = "dst") -> Any:
    """Write a digitized file in the format a particular machine reads.

    The digitizer always writes DST (Tajima), which most commercial machines accept.
    Use this only when the machine needs something else. The new file is read back and
    its stitch count compared with the source.

    file: a name in out/ (with or without ".dst") or a full path to a DST.
    format: one of dst, pes, pec, jef, exp, vp3, xxx, u01.
    """
    try:
        return _text(pipeline.export(ws, file, format))
    except GridError as error:
        return _failed(error)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
