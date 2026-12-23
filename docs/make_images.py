"""Make the pictures the README shows, from the pipeline itself.

    python docs/make_images.py

Every picture is drawn from a real machine file that this code digitizes in a
temporary folder, so the README never shows something the tools cannot make. The
monogram pictures need the Georgia Bold font; give another with --font.
"""

from __future__ import annotations

import argparse
import io
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from kaftan import pipeline
from kaftan.dstio import read_file
from kaftan.grid import thread_hex
from kaftan.motifs import BUILTIN_QUARTERS
from kaftan.preview import FABRIC, THREAD_MM, render_file
from kaftan.workspace import Workspace

OUT = Path(__file__).resolve().parent / "images"
MARGIN_MM = 3.0


def picture(machine_file: str | Path, px_per_mm: float, quarter_turn: bool = False) -> Image.Image:
    """A whole machine file with an even margin and no scale bar."""
    data = read_file(Path(machine_file))
    points = [p for block in data.blocks for run in block.runs for p in run]
    width = (max(p[0] for p in points) - min(p[0] for p in points)) / 10
    height = (max(p[1] for p in points) - min(p[1] for p in points)) / 10
    region = (-MARGIN_MM, -MARGIN_MM, width + 2 * MARGIN_MM, height + 2 * MARGIN_MM)
    png, _ = render_file(Path(machine_file), px_per_mm=px_per_mm, region_mm=region)
    image = Image.open(io.BytesIO(png)).convert("RGB")
    return image.rotate(90, expand=True) if quarter_turn else image


def save(image: Image.Image, name: str) -> None:
    path = OUT / name
    image.quantize(colors=48, dither=Image.Dither.NONE).save(path, optimize=True)
    print(f"{name}: {image.width} x {image.height} px, {path.stat().st_size / 1024:.0f} KB")


def animation(machine_file: str | Path, threads: list[str], name: str, px_per_mm: float = 8.0,
              stitches_per_frame: int = 6, smooth: int = 2) -> None:
    """The file being sewn, stitch by stitch, in the order the machine will sew it."""
    data = read_file(Path(machine_file))
    points = [p for block in data.blocks for run in block.runs for p in run]
    left = min(p[0] for p in points) / 10 - MARGIN_MM
    top = min(p[1] for p in points) / 10 - MARGIN_MM
    side_w = max(p[0] for p in points) / 10 + MARGIN_MM - left
    side_h = max(p[1] for p in points) / 10 + MARGIN_MM - top
    scale = px_per_mm * smooth
    caption_px = 24
    final = (round(side_w * px_per_mm), round(side_h * px_per_mm) + caption_px)
    canvas = Image.new("RGB", (round(side_w * scale), round(side_h * scale)), thread_hex(FABRIC))
    draw = ImageDraw.Draw(canvas)
    line = max(1, round(THREAD_MM * scale))
    font = ImageFont.load_default(size=13)
    total = sum(len(run) - 1 for block in data.blocks for run in block.runs if len(run) > 1)

    def frame(needle: tuple[float, float] | None, text: str) -> Image.Image:
        shot = canvas.copy()
        if needle:
            r = scale * 0.55
            ImageDraw.Draw(shot).ellipse([needle[0] - r, needle[1] - r, needle[0] + r, needle[1] + r], fill="#2B2B2B")
        small = shot.resize((final[0], final[1] - caption_px), Image.LANCZOS)
        whole = Image.new("RGB", final, "#E7E1D4")
        whole.paste(small, (0, 0))
        ImageDraw.Draw(whole).text((final[0] / 2, final[1] - caption_px / 2), text, fill="#4A463E", font=font, anchor="mm")
        return whole

    frames, sewn = [frame(None, "ready to sew")], 0
    for index, block in enumerate(data.blocks):
        thread = threads[index % len(threads)]
        ink = thread_hex(thread)
        for run in block.runs:
            xy = [((x / 10 - left) * scale, (y / 10 - top) * scale) for x, y in run]
            for start, end in zip(xy, xy[1:]):
                draw.line([start, end], fill=ink, width=line)
                sewn += 1
                if sewn % stitches_per_frame == 0:
                    frames.append(frame(end, f"{thread} thread  ·  stitch {sewn} of {total}"))
    frames.append(frame(None, f"done  ·  {total} stitches, {data.trims} trims"))

    # One palette for every frame, taken from the finished picture. A block of the
    # needle colour is added first so that the needle keeps its own dark colour.
    palette = frames[-1].copy()
    ImageDraw.Draw(palette).rectangle([0, 0, final[0] // 3, final[1] // 3], fill="#2B2B2B")
    palette = palette.quantize(colors=32, dither=Image.Dither.NONE)
    indexed = [shot.quantize(palette=palette, dither=Image.Dither.NONE) for shot in frames]
    durations = [900] + [70] * (len(indexed) - 2) + [3200]
    path = OUT / name
    indexed[0].save(path, save_all=True, append_images=indexed[1:], duration=durations, loop=0, optimize=True)
    print(f"{name}: {final[0]} x {final[1]} px, {len(indexed)} frames, {path.stat().st_size / 1024:.0f} KB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--font", default="Georgia Bold", help="font for the monogram pictures")
    font = parser.parse_args().font
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        ws = Workspace(Path(folder))

        def made(design: str) -> str:
            return pipeline.digitize_design(ws, design)["files"][0]["file"]

        # The six built-in motifs.
        for motif in BUILTIN_QUARTERS:
            save(picture(made(motif), 7), f"motif_{motif}.png")

        # The pieces the README describes.
        pipeline.compose_kaftan(ws, "front_strip", "placket", ["diamond", "star"], None, 400, 2.0, border="ladder")
        save(picture(made("front_strip"), 3, quarter_turn=True), "placket.png")
        pipeline.compose_kaftan(ws, "cuff_band", "cuff", ["petal_flower", "cross"], 46, 240, 2.0, border="line")
        save(picture(made("cuff_band"), 4), "cuff.png")
        pipeline.create_monogram(ws, "AB", font, 30, 2.0)
        save(picture(made("monogram_ab"), 6), "monogram_ab.png")
        pipeline.compose_kaftan(ws, "pocket_ab", "pocket", ["star"], 124, 152, 2.0, border="double", monogram="monogram_ab")
        save(picture(made("pocket_ab"), 4), "pocket_ab.png")

        # A small motif from the README's drawing lesson, and one motif being sewn.
        pipeline.generate_ornament(ws, "small_diamond", ["..G", ".GL", "GLL"], size=3)
        save(picture(made("small_diamond"), 14), "small_diamond.png")
        animation(made("tulip_medallion"), ["gold", "lavender"], "stitching.gif")


if __name__ == "__main__":
    main()
