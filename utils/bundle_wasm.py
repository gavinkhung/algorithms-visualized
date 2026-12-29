#!/usr/bin/env python3
"""Prepare one chapter's notebook for the browser build.

``marimo export html-wasm`` packs the local modules a notebook imports
(``algoviz/`` and its ``pseudocode/`` files) but not the packages those need.
This writes a copy of ``notebooks/chapter.py`` that imports one chapter and lists
the packages in a PEP 723 header.

    python3 utils/bundle_wasm.py array_sorting -o build/standalone
"""

from __future__ import annotations

import argparse
import re
import shutil
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / "notebooks" / "chapter.py"
LOAD = re.compile(r"^( *)chapter = chapters\.load\(.*\)$", re.M)
CSS_FILE = re.compile(r'\bcss_file="([^"]+)"')


def dependencies(chapter: str) -> list[str]:
    """Packages the chapter needs installed in the browser.

    scienceplots comes from PyPI, so it is pinned to the tested version; the
    others come with Pyodide. networkx is only needed for graph layouts.
    """
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    version = next(p["version"] for p in lock["package"]
                   if p["name"] == "scienceplots")
    source = (ROOT / "algoviz" / "chapters" / f"{chapter}.py").read_text()
    return ["matplotlib", "pillow", f"scienceplots=={version}"] + (
        ["networkx"] if "Graphs(" in source else []
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter")
    parser.add_argument("-o", "--output", type=Path,
                        default=Path("build/standalone"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    source, found = LOAD.subn(
        rf"\1from algoviz.chapters.{args.chapter} import CHAPTER as chapter",
        NOTEBOOK.read_text())
    if found != 1:
        raise SystemExit(f"no `chapter = chapters.load(...)` line in {NOTEBOOK}")
    # css_file is relative to the notebook, so the sheet moves with it.
    css = CSS_FILE.search(source)
    if css:
        sheet = NOTEBOOK.parent / css[1]
        shutil.copy(sheet, args.output)
        source = source.replace(css[0], f'css_file="{sheet.name}"')

    needs = "".join(f'#     "{name}",\n' for name in dependencies(args.chapter))
    header = f"# /// script\n# dependencies = [\n{needs}# ]\n# ///\n"
    (args.output / f"{args.chapter}.py").write_text(header + source)


if __name__ == "__main__":
    main()
