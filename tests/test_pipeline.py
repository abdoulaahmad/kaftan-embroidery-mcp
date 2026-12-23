"""End-to-end tests. Each one drives the pipeline the way a designer would and then
judges the machine file that came out, not the code that made it."""

from __future__ import annotations

import json
import math
from pathlib import Path

import anyio
import pytest

from kaftan import pipeline
from kaftan.check import check_file, recover_grid
from kaftan.digitize import Settings, digitize, split_rows
from kaftan.dstio import read_file, write_plan
from kaftan.grid import Grid, GridError
from kaftan.motifs import BUILTIN_QUARTERS, build_motif, builtin, problems_in
from kaftan.workspace import Workspace

REFERENCE = Path(__file__).resolve().parents[1] / "reference"
# File -> (width mm, height mm, cross mm, stitches, trims), from the project brief.
BRIEF = {
    "kaftan_strip": (46, 404, 2.0, 4368, 47),
    "kaftan_pocket": (124, 152, 2.0, 5377, 93),
    "knot_strip": (71, 406, 1.34, 10680, 31),
    "knot_pocket": (60, 138, 1.34, 3274, 5),
}
needs_reference = pytest.mark.skipif(
    not all((REFERENCE / f"{name}.dst").is_file() for name in BRIEF),
    reason="the four reference DST files are not in reference/",
)


@pytest.fixture
def ws(tmp_path: Path) -> Workspace:
    return Workspace(tmp_path)


# ---- the art step -----------------------------------------------------------

def test_quarter_is_mirrored_into_a_17_square_motif():
    grid = build_motif(BUILTIN_QUARTERS["diamond"])
    assert (grid.width, grid.height) == (17, 17)
    assert grid.rows() == [row[::-1] for row in grid.rows()]  # left-right mirror
    assert grid.rows() == grid.rows()[::-1]  # top-bottom mirror


@pytest.mark.parametrize("name", list(BUILTIN_QUARTERS))
def test_every_builtin_motif_passes_the_checker(name):
    assert problems_in(BUILTIN_QUARTERS[name]) == []


def test_checker_rejects_wrong_size_floating_square_and_unknown_letter():
    assert "9 x 9" in problems_in(["GG", "GG"])[0]
    lonely = ["G........"] + ["........." for _ in range(6)] + [".......GG", ".......GG"]
    assert any("floats on its own" in problem for problem in problems_in(lonely))
    bad_letter = ["........X"] + ["........G" for _ in range(8)]
    assert any("'X'" in problem for problem in problems_in(bad_letter))
    with pytest.raises(GridError):
        build_motif(["GG", "GG"])


def test_generate_ornament_reports_problems_instead_of_saving(ws):
    facts, grid = pipeline.generate_ornament(ws, "broken", ["G.", ".."], size=2)
    assert facts["ok"] is False and grid is None and not (ws.motifs / "broken.json").exists()
    facts, grid = pipeline.generate_ornament(ws, "tiny", ["..G", ".GL", "GLL"], size=3)
    assert facts["ok"] and facts["squares"] == [5, 5] and (ws.motifs / "tiny.json").is_file()


# ---- digitizing and checking ------------------------------------------------

@pytest.mark.parametrize("name", list(BUILTIN_QUARTERS))
@pytest.mark.parametrize("cross_mm,passes", [(2.0, 2), (1.34, 2), (2.0, 4)])
def test_every_cross_is_sewn_and_nothing_else(tmp_path, name, cross_mm, passes):
    grid = builtin(name)
    grid.cross_mm = cross_mm
    path = write_plan(digitize(grid, Settings(cross_mm=cross_mm, passes=passes)), grid, tmp_path / "m.dst")
    report = check_file(path, expected=grid, passes=passes)
    assert report["ok"], report["problems"]
    assert report["against_design"] == {
        "crosses_expected": len(grid.cells), "missing": 0, "extra": 0, "wrong_colour": 0,
    }
    sewn = grid.cropped()  # the petal flower leaves its outer row of squares empty
    assert report["size_mm"] == [pytest.approx(sewn.width * cross_mm, abs=0.11),
                                 pytest.approx(sewn.height * cross_mm, abs=0.11)]
    assert report["stitch_mm"]["longest"] <= cross_mm * math.sqrt(2) * 1.1  # nothing crosses bare fabric
    assert report["stitch_mm"]["shortest"] >= 0.3


def test_the_checker_catches_a_missing_leg(tmp_path):
    grid = builtin("diamond")
    grid.cross_mm = 2.0
    plan = digitize(grid, Settings(cross_mm=2.0))
    run = plan.blocks[0].runs[0]
    # Remove a stretch of real stitches, as a broken digitizer might.
    del run[10:40]
    path = write_plan(plan, grid, tmp_path / "broken.dst")
    report = check_file(path, expected=grid)
    assert not report["ok"]
    assert any("sewn fewer than" in p or "missing" in p or "longest stitch" in p for p in report["problems"])


def test_the_checker_catches_a_design_that_does_not_match(tmp_path):
    grid = builtin("cross")
    grid.cross_mm = 2.0
    path = write_plan(digitize(grid), grid, tmp_path / "cross.dst")
    other = builtin("cross")
    other.cross_mm = 2.0
    del other.cells[(8, 8)]
    other.cells[(8, 0)] = "L"
    report = check_file(path, expected=other)
    assert not report["ok"]
    assert report["against_design"]["extra"] == 1 and report["against_design"]["wrong_colour"] == 1


def test_gold_sews_before_lavender_and_trims_match_the_grid(tmp_path):
    grid = builtin("petal_flower")
    grid.cross_mm = 2.0
    plan = digitize(grid)
    assert [block.colour for block in plan.blocks] == ["G", "L"]
    data = read_file(write_plan(plan, grid, tmp_path / "f.dst"))
    assert data.colour_changes == 1
    assert data.trims == sum(len(grid.components(c)) - 1 for c in grid.colours()) == plan.trims


def test_hoop_check(tmp_path):
    grid = builtin("star")
    grid.cross_mm = 2.0
    path = write_plan(digitize(grid), grid, tmp_path / "s.dst")
    assert check_file(path, hoop_mm=(100, 100))["hoop"]["fits"]
    small = check_file(path, hoop_mm=(40, 40))
    assert not small["ok"] and not small["hoop"]["fits"]
    # The star is 34 x 34 mm. Splitting only helps when the piece is narrow enough for the hoop.
    assert "too wide for this hoop" in small["problems"][0]
    narrow = check_file(path, hoop_mm=(60, 40))
    assert not narrow["hoop"]["fits"] and "would need 2 pieces" in narrow["problems"][0]


# ---- the reference files ----------------------------------------------------

@needs_reference
@pytest.mark.parametrize("name", list(BRIEF))
def test_reference_files_read_back_as_the_brief_says(name):
    width, height, cross_mm, stitches, trims = BRIEF[name]
    data = read_file(REFERENCE / f"{name}.dst")
    assert (data.stitches, data.trims, data.colour_changes) == (stitches, trims, 1)
    grid, _ = recover_grid(data)  # cross size measured from the file
    assert grid.cross_mm == pytest.approx(cross_mm, abs=0.005)
    assert grid.size_mm() == (pytest.approx(width, abs=0.6), pytest.approx(height, abs=0.6))


@needs_reference
@pytest.mark.parametrize("name", list(BRIEF))
def test_reference_designs_survive_the_rebuilt_pipeline(ws, name):
    width, height, cross_mm, _, trims = BRIEF[name]
    _, grid = pipeline.import_file(ws, REFERENCE / f"{name}.dst", name, cross_mm)
    result = pipeline.digitize_design(ws, name)
    entry = result["files"][0]
    assert result["ok"], entry["problems"]
    assert entry["trims"] == trims
    assert entry["size_mm"] == [pytest.approx(width, abs=0.6), pytest.approx(height, abs=0.6)]
    # The file we wrote holds exactly the crosses of the file we read.
    again, _ = recover_grid(read_file(Path(entry["file"])), cross_mm)
    assert again.cells == grid.cells


# ---- initials -----------------------------------------------------------------

def _any_font() -> str:
    from kaftan.monogram import list_fonts

    fonts = list_fonts()
    if not fonts:
        pytest.skip("no fonts on this computer")
    for wanted in ("Georgia Bold", "Arial Bold", "DejaVu Sans Bold"):
        if wanted in fonts:
            return wanted
    return sorted(fonts)[0]


def test_monogram_is_made_from_a_font_at_the_asked_height(ws):
    facts, grid = pipeline.create_monogram(ws, "AB", _any_font(), height_mm=30, cross_mm=2.0)
    assert facts["capital_height_mm"] == 30.0
    assert 15 <= grid.height <= 20 and grid.floating() == []
    assert (ws.motifs / "monogram_ab.json").is_file()
    with pytest.raises(GridError, match="too few to read"):
        pipeline.create_monogram(ws, "AB", _any_font(), height_mm=8, cross_mm=2.0)
    with pytest.raises(GridError, match="No font named"):
        pipeline.create_monogram(ws, "AB", "No Such Font Anywhere")


@needs_reference
def test_initials_go_into_the_open_pocket_frame_without_touching_it(ws):
    _, base = pipeline.import_file(ws, REFERENCE / "kaftan_pocket.dst", "kaftan_pocket", 2.0)
    pipeline.create_monogram(ws, "AB", _any_font(), height_mm=30, cross_mm=2.0)
    facts, grid = pipeline.compose_kaftan(ws, "pocket_ab", base="kaftan_pocket", monogram="monogram_ab")
    assert set(base.cells) < set(grid.cells)  # nothing overwritten, something added
    assert all(grid.cells[cell] == value for cell, value in base.cells.items())
    assert (grid.width, grid.height) == (base.width, base.height)
    result = pipeline.digitize_design(ws, "pocket_ab")
    assert result["ok"], result["files"][0]["problems"]
    # Moving it onto the frame is refused.
    with pytest.raises(GridError, match="would touch"):
        pipeline.compose_kaftan(ws, "bad", base="kaftan_pocket", monogram="monogram_ab",
                                monogram_position="centre", monogram_offset=(0, 30))


# ---- composing ----------------------------------------------------------------

def test_placket_cuff_and_pocket_come_out_at_the_asked_size(ws):
    facts, strip = pipeline.compose_kaftan(ws, "strip", "placket", ["diamond", "star"], length_mm=400,
                                           cross_mm=2.0, border="ladder")
    assert facts["size_mm"] == [50.0, 400.0] and facts["placed"] == 10  # 17 + 2 * (3 + 1) squares wide
    assert strip.floating() == []
    facts, _ = pipeline.compose_kaftan(ws, "cuff", "cuff", ["cross"], length_mm=240, cross_mm=2.0)
    assert facts["size_mm"] == [240.0, 42.0] and facts["placed"] == 6
    facts, _ = pipeline.compose_kaftan(ws, "pocket", "pocket", ["petal_flower"], width_mm=120,
                                       length_mm=140, cross_mm=2.0, border="double")
    assert facts["size_mm"] == [120.0, 140.0]
    for name in ("strip", "cuff", "pocket"):
        assert pipeline.digitize_design(ws, name)["ok"]
    with pytest.raises(GridError, match="does not fit"):
        pipeline.compose_kaftan(ws, "thin", "placket", ["star"], width_mm=20, length_mm=400, cross_mm=2.0)
    with pytest.raises(GridError, match="Nothing is saved under"):
        pipeline.compose_kaftan(ws, "x", "placket", ["no_such_motif"], length_mm=100)


def test_a_long_strip_is_split_at_gaps_into_pieces_that_fit(ws):
    _, strip = pipeline.compose_kaftan(ws, "strip", "placket", ["diamond"], length_mm=400, cross_mm=2.0,
                                       border="none")
    pieces = split_rows(strip, 75)
    assert pieces[0][0] == 0 and pieces[-1][1] == strip.height
    assert all(a[1] == b[0] for a, b in zip(pieces, pieces[1:]))
    assert all(after - first <= 75 for first, after in pieces)
    per_row = [sum(1 for (_, y) in strip.cells if y == row) for row in range(strip.height)]
    assert all(per_row[cut - 1] == 0 or per_row[cut] == 0 for _, cut in pieces[:-1])  # cuts fall in gaps
    result = pipeline.digitize_design(ws, "strip", split_mm=150)
    assert result["ok"] and len(result["files"]) == len(pieces)
    assert all(entry["size_mm"][1] <= 150 for entry in result["files"])
    crosses = sum(pipeline.check_design(ws, Path(e["file"]).name)["crosses"] for e in result["files"])
    assert crosses == len(strip.cells)


# ---- preview and export -------------------------------------------------------

def test_preview_and_export(ws):
    ws.save(_with_cross(builtin("tulip_medallion"), 2.0), "tulip", "design")
    pipeline.digitize_design(ws, "tulip")
    facts, png = pipeline.make_preview(ws, "tulip")
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and Path(facts["saved"]).is_file()
    assert facts["threads_drawn"] == ["gold", "lavender"]
    for extension in ("pes", "jef", "exp"):
        result = pipeline.export(ws, "tulip", extension)
        assert result["ok"] and Path(result["file"]).suffix == f".{extension}"
    with pytest.raises(GridError, match="Cannot export"):
        pipeline.export(ws, "tulip", "svg")
    # A file from another folder never overwrites the picture of a file in out/ with the same name.
    elsewhere = ws.root / "elsewhere" / "tulip.dst"
    elsewhere.parent.mkdir()
    elsewhere.write_bytes((ws.out / "tulip.dst").read_bytes())
    other, _ = pipeline.make_preview(ws, str(elsewhere))
    assert Path(other["saved"]).name == "elsewhere_tulip.png" and Path(facts["saved"]).name == "tulip.png"


def _with_cross(grid: Grid, cross_mm: float) -> Grid:
    grid.cross_mm = cross_mm
    return grid


# ---- where files are kept -----------------------------------------------------

def test_workspace_is_the_named_folder_then_the_checkout_then_a_home_folder(tmp_path, monkeypatch):
    from kaftan import workspace

    monkeypatch.setenv("KAFTAN_WORKSPACE", str(tmp_path / "named"))
    assert workspace.find_root() == (tmp_path / "named").resolve()
    monkeypatch.delenv("KAFTAN_WORKSPACE")
    assert workspace.find_root() == Path(__file__).resolve().parents[1]
    # Installed from PyPI there is no checkout around the code, and the folder the
    # server was started from must not be used: an AI app may start it anywhere.
    monkeypatch.setattr(workspace, "__file__", str(tmp_path / "site-packages" / "kaftan" / "workspace.py"))
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path / "home"))
    monkeypatch.chdir(tmp_path)
    assert workspace.find_root() == tmp_path / "home" / "kaftan-embroidery"


# ---- the MCP server -----------------------------------------------------------

def test_server_offers_the_seven_tools_and_runs_the_whole_pipeline(ws, monkeypatch):
    from mcp import Client

    from kaftan import server as module

    monkeypatch.setattr(module, "ws", ws)

    async def talk():
        async with Client(module.server) as client:
            tools = {tool.name for tool in (await client.list_tools()).tools}
            assert tools == {"generate_ornament", "create_monogram", "compose_kaftan", "digitize",
                             "check_design", "preview", "export"}

            async def call(tool, /, **arguments):
                result = await client.call_tool(tool, arguments)
                assert not result.is_error, result.content
                kinds = [block.type for block in result.content]
                return json.loads(result.content[0].text), kinds

            facts, kinds = await call("generate_ornament", name="knotlet", size=3,
                                      rows=["..G", ".GL", "GLL"])
            assert facts["ok"] and kinds == ["text", "image"]
            facts, kinds = await call("generate_ornament", name="bad", size=3, rows=["G..", "...", "..G"])
            assert facts["ok"] is False and facts["problems"] and kinds == ["text"]
            facts, _ = await call("compose_kaftan", name="band", piece="cuff", motifs=["knotlet", "diamond"],
                                  length_mm=200, cross_mm=2.0)
            assert facts["ok"] and facts["size_mm"][0] == 200.0
            facts, _ = await call("digitize", design="band")
            assert facts["ok"] and facts["thread_order"] == ["gold", "lavender"]
            facts, _ = await call("check_design", file="band", hoop_mm=[260, 160])
            assert facts["ok"] and facts["hoop"]["fits"] and facts["against_design"]["missing"] == 0
            facts, kinds = await call("preview", file="band")
            assert kinds == ["text", "image"] and Path(facts["saved"]).is_file()
            facts, _ = await call("export", file="band", format="pes")
            assert facts["ok"]
            facts, _ = await call("digitize", design="nothing_here")
            assert facts["ok"] is False and "Nothing is saved under" in facts["problem"]

    anyio.run(talk)
