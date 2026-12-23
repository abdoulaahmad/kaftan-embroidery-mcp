"""Where things are kept.

    motifs/     small grids to place: ornaments and monograms, one JSON file each
    designs/    finished garment pieces, one JSON file each
    out/        machine files, previews and a small record beside each machine file
    fonts/      optional extra font files for monograms
    fabrics.json  stitch settings per fabric; edit after the test sew

The folder is the one KAFTAN_WORKSPACE names. Without that setting it is the project
folder when the code runs from a source checkout, and otherwise a folder called
kaftan-embroidery in the user's home folder. It is never the folder the server happens
to be started from, because an AI app may start it anywhere.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .grid import Grid, GridError
from .motifs import BUILTIN_QUARTERS, builtin

NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
HOME_FOLDER = "kaftan-embroidery"

DEFAULT_FABRICS = {
    "_note": (
        "Stitch settings per fabric. These are starting points that have not been sewn. "
        "Change them after the test sew; the pipeline reads this file every time it digitizes."
    ),
    "default": {
        "passes": 2,
        "tie_mm": 0.7,
        "tie_repeats": 2,
        "advice": "The standard weight: two stitches on every leg. Sew on scrap fabric with backing before the real garment.",
    },
    "light": {
        "passes": 2,
        "tie_mm": 0.6,
        "tie_repeats": 2,
        "advice": "For thin, soft cloth. If it puckers, use a firmer backing or a larger cross before adding thread.",
    },
    "heavy": {
        "passes": 4,
        "tie_mm": 0.8,
        "tie_repeats": 2,
        "advice": "For thick or textured cloth, where thin stitches sink in. Four stitches on every leg; about twice the sewing time.",
    },
}


def find_root() -> Path:
    named = os.environ.get("KAFTAN_WORKSPACE")
    if named:
        return Path(named).expanduser().resolve()
    project = Path(__file__).resolve().parents[2]
    if (project / "pyproject.toml").is_file() and (project / "src" / "kaftan").is_dir():
        return project
    return Path.home() / HOME_FOLDER


def clean_name(name: str, what: str = "name") -> str:
    cleaned = re.sub(r"[^a-z0-9_-]+", "_", name.strip().lower()).strip("_")
    if not NAME.match(cleaned):
        raise GridError(
            f"{name!r} cannot be used as a {what}. Use letters, digits, - and _, up to 48 characters."
        )
    return cleaned


class Workspace:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else find_root()
        self.motifs = self.root / "motifs"
        self.designs = self.root / "designs"
        self.out = self.root / "out"
        self.fonts = self.root / "fonts"
        self.fabrics_file = self.root / "fabrics.json"

    # ---- grids ---------------------------------------------------------------

    def _names(self, folder: Path) -> list[str]:
        return sorted(path.stem for path in folder.glob("*.json")) if folder.is_dir() else []

    def motif_names(self) -> list[str]:
        return sorted(set(self._names(self.motifs)) | set(BUILTIN_QUARTERS))

    def design_names(self) -> list[str]:
        return self._names(self.designs)

    def load(self, name: str, kinds: tuple[str, ...] = ("motif", "design")) -> Grid:
        """Find a grid by name: saved motifs first, then built-in motifs, then designs."""
        key = clean_name(name)
        if "motif" in kinds:
            path = self.motifs / f"{key}.json"
            if path.is_file():
                return Grid.from_dict(json.loads(path.read_text(encoding="utf-8")))
            if key in BUILTIN_QUARTERS:
                return builtin(key)
        if "design" in kinds:
            path = self.designs / f"{key}.json"
            if path.is_file():
                return Grid.from_dict(json.loads(path.read_text(encoding="utf-8")))
        parts = []
        if "motif" in kinds:
            parts.append("Motifs: " + (", ".join(self.motif_names()) or "none") + ".")
        if "design" in kinds:
            parts.append("Designs: " + (", ".join(self.design_names()) or "none") + ".")
        raise GridError(f"Nothing is saved under the name {name!r}. " + " ".join(parts))

    def save(self, grid: Grid, name: str, kind: str) -> Path:
        key = clean_name(name)
        folder = self.motifs if kind == "motif" else self.designs
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{key}.json"
        path.write_text(json.dumps(grid.to_dict(), indent=1) + "\n", encoding="utf-8")
        return path

    # ---- machine files ---------------------------------------------------------

    def out_path(self, name: str, extension: str) -> Path:
        self.out.mkdir(parents=True, exist_ok=True)
        return self.out / f"{clean_name(name)}.{extension.lstrip('.')}"

    def find_file(self, file: str) -> Path:
        """A machine file given as a name in out/ (with or without .dst) or as a path."""
        given = Path(file).expanduser()
        candidates = [given] if given.is_absolute() else [
            self.out / file, self.out / f"{file}.dst", self.root / file, self.root / "reference" / file,
            self.root / "reference" / f"{file}.dst",
        ]
        for candidate in candidates:
            if candidate.is_file():
                return candidate.resolve()
        made = sorted(path.name for path in self.out.glob("*.dst")) if self.out.is_dir() else []
        raise GridError(
            f"No machine file was found for {file!r}. Files in out/: " + (", ".join(made) or "none")
            + ". Give a name from that list or a full path."
        )

    def record_path(self, machine_file: Path) -> Path:
        return machine_file.with_suffix(".record.json")

    def write_record(self, machine_file: Path, record: dict) -> None:
        self.record_path(machine_file).write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")

    def read_record(self, machine_file: Path) -> dict | None:
        path = self.record_path(machine_file)
        if path.is_file():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
        return None

    # ---- fabric settings -------------------------------------------------------

    def fabrics(self) -> dict:
        if not self.fabrics_file.is_file():
            self.root.mkdir(parents=True, exist_ok=True)
            self.fabrics_file.write_text(json.dumps(DEFAULT_FABRICS, indent=1) + "\n", encoding="utf-8")
        try:
            data = json.loads(self.fabrics_file.read_text(encoding="utf-8"))
        except ValueError as error:
            raise GridError(f"fabrics.json is not valid JSON: {error}") from error
        return {name: value for name, value in data.items() if isinstance(value, dict)}

    def fabric(self, name: str) -> dict:
        fabrics = self.fabrics()
        if name not in fabrics:
            raise GridError(f"No fabric named {name!r} in fabrics.json. Choose one of: {', '.join(fabrics)}.")
        return fabrics[name]
