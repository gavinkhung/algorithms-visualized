#!/usr/bin/env python3
"""Render every algorithm to an animated GIF for the book's landing page.

    python3 utils/make_gifs.py                 # all of them
    python3 utils/make_gifs.py mst hashing     # just those chapters

Writes ``book/gifs/<chapter>_<algorithm>.gif``.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algoviz import anim, chapters  # noqa: E402


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def build(chapter, out_dir):
    """Write a GIF of each of the chapter's algorithms, all of them one size.

    A chapter is one section of cards on the home page, so its animations share
    the size of the largest one and its cards line up.
    """
    runs, failed = {}, 0
    for name in chapters.load(chapter).algorithms:
        run, render = chapters.load(chapter).run_card(name)
        if run.error:
            print(f"  SKIP {chapter}/{name}: {run.error}")
            failed += 1
            continue
        if not run.frames:
            print(f"  FAIL {chapter}/{name}: no frames to animate")
            failed += 1
            continue
        try:
            runs[name] = anim.rendered(anim.thin(run.frames), render)
        except Exception as exc:  # noqa: BLE001
            print(f"  FAIL {chapter}/{name}: {type(exc).__name__}: {exc}")
            failed += 1
    if not runs:
        return [], failed

    sizes = [anim.extent(images) for images in runs.values()]
    size = max(w for w, _ in sizes), max(h for _, h in sizes)
    written = []
    for name, images in runs.items():
        target = out_dir / f"{chapter}_{slug(name)}.gif"
        target.write_bytes(anim.encode(anim.pad(images, size)))
        print(f"  {target.name}  ({len(images)} frames, {size[0]}x{size[1]}, "
              f"{target.stat().st_size // 1024} KB)")
        written.append(target)
    return written, failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapters", nargs="*", default=None,
                        help="chapters to build; default is all")
    parser.add_argument("-o", "--output", type=Path,
                        default=ROOT / "book" / "gifs")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    chosen = args.chapters or chapters.names()
    total = failures = 0
    for chapter in chosen:
        if chapter not in chapters.names():
            raise SystemExit(
                f"unknown chapter {chapter!r}; "
                f"choose from {', '.join(chapters.names())}"
            )
        print(f"--- {chapter} ---")
        written, failed = build(chapter, args.output)
        total += len(written)
        failures += failed
    print(f"\nwrote {total} gifs into {args.output}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
