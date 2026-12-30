#!/usr/bin/env python3
"""Check chapters, and say what is wrong with each.

    python3 utils/validate.py                # all of them
    python3 utils/validate.py mst hashing    # just those chapters

Runs every algorithm on every kind of input, with each slider at its lowest, first and
highest value, and checks that the run fits in a downloaded GIF. Draws every step on the
home page's input, and the first, last and one in between on the others. Looks for the
chapter's page too.
"""

from __future__ import annotations

import argparse
import io
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from algoviz import chapters  # noqa: E402
from algoviz.anim import thin  # noqa: E402
from algoviz.chapter import Slider  # noqa: E402
from algoviz.ui import DOWNLOAD_GIF_FRAMES  # noqa: E402


def located(exc):
    """``exc`` with the last line of the project it went through.

    Not for an error raised on purpose there: its message already explains it.
    """
    at = [step for step in traceback.extract_tb(exc.__traceback__)
          if Path(step.filename).is_relative_to(ROOT)
          and ".venv" not in Path(step.filename).parts]
    text = f"{type(exc).__name__}: {exc}"
    if not at or at[-1].line.startswith("raise "):
        return text
    file = Path(at[-1].filename).relative_to(ROOT)
    return f"{text}\n    {file}:{at[-1].lineno}: {at[-1].line}"


def picture(render, frame):
    out = io.BytesIO()
    render(frame).savefig(out, format="rgba", dpi=40)
    return out.getvalue()


def drawing_problems(render, frames, count):
    """What goes wrong when ``count`` of the steps are drawn, spread over the run."""
    for step, frame in thin(list(enumerate(frames, 1)), count):
        try:
            picture(render, frame)
        except Exception as exc:  # noqa: BLE001
            yield f"step {step} of {len(frames)}: {located(exc)}"


def settings(chapter):
    """``(size, options)`` with each slider at its ends, and the rest as they start."""
    size = chapter.source.size
    first = {key: spec.first for key, spec in chapter.options.items()}
    yield size.first, first
    for n in {size.low, size.high} - {size.first}:
        yield n, first
    for key, spec in chapter.options.items():
        if isinstance(spec, Slider):
            for value in {spec.low, spec.high} - {spec.first}:
                yield size.first, first | {key: value}


def algorithm_problems(chapter, name):
    """What goes wrong on the home page's input, and on each kind of input."""
    run, render = chapter.run_card(name)
    if run.error:
        yield f"on the home page's input: {run.error}"
        return
    broken = list(drawing_problems(render, run.frames, len(run.frames)))
    if broken:
        yield f"on the home page's input, {broken[0]}"
        return
    if picture(render, run.frames[0]) == picture(render, run.frames[-1]):
        yield ("the first and last pictures are the same: does the figure know the "
               "names of the variables?")

    ran = False
    for kind in chapter.source.kinds:
        for n, options in settings(chapter):
            where = ", ".join([f"on {kind} input of size {n}",
                               *(f"{key} {value}" for key, value in options.items())])
            where += ": "
            text = chapter.source.example(kind, n)
            try:
                data = chapter.source.read(text, kind)
            except ValueError as exc:
                yield f"{where}the input box refuses it: {exc}"
                continue
            try:
                args = chapter.args(name, data, options)
            except ValueError:
                continue    # the chapter refuses this input
            ran = True
            run, render = chapter.run(name, chapter.sources[name], text, kind, options)
            if run.error:
                yield where + run.error
                continue
            if len(run.frames) > DOWNLOAD_GIF_FRAMES:
                yield (f"{where}{len(run.frames)} steps, but a downloaded GIF holds "
                       f"{DOWNLOAD_GIF_FRAMES}. Lower the slider's highest value")
            for problem in drawing_problems(render, run.frames, 3):
                yield where + problem
            try:
                for frame in run.frames if chapter.readout else ():
                    chapter.readout(frame)
                if chapter.warn:
                    chapter.warn(name, run.frames, args)
            except Exception as exc:  # noqa: BLE001
                yield where + located(exc)
    if not ran:
        yield "the chapter refuses every kind of input"


def page_problems(name):
    pages = [page for page in (ROOT / "book").glob("*.md")
             if f"/embed/{name}.html" in page.read_text()]
    if not pages:
        yield f"no page in book/ has an <iframe> of /embed/{name}.html"
    for page in pages:
        if f"file: {page.name}" not in (ROOT / "book" / "myst.yml").read_text():
            yield f"book/{page.name} is not in book/myst.yml"


def problems(name):
    """Everything wrong with the chapter ``name``, as a list of messages."""
    try:
        chapter = chapters.load(name)
    except Exception as exc:  # noqa: BLE001
        return [located(exc)]
    found = []
    for algorithm in chapter.algorithms:
        try:
            # Often one mistake, repeated for each input: the first is enough.
            found += [f"{algorithm}, {problem}" for problem in
                      list(algorithm_problems(chapter, algorithm))[:1]]
        except Exception as exc:  # noqa: BLE001
            found.append(f"{algorithm}: {located(exc)}")
    return found + list(page_problems(name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapters", nargs="*", help="chapters to check; default is all")
    chosen = parser.parse_args().chapters or chapters.names()
    for name in chosen:
        if name not in chapters.names():
            raise SystemExit(f"unknown chapter {name!r}; "
                             f"choose from {', '.join(chapters.names())}")
    failed = False
    with ProcessPoolExecutor(max_workers=min(4, len(chosen))) as pool:
        for name, found in zip(chosen, pool.map(problems, chosen)):
            failed |= bool(found)
            print(f"{'✗' if found else '✓'} {name}", flush=True)
            for problem in found:
                print(f"  - {problem}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
