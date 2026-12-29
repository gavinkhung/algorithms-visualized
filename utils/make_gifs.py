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
    written, failed = [], 0
    for name in chapters.load(chapter).algorithms:
        target = out_dir / f"{chapter}_{slug(name)}.gif"
        run, render = chapters.load(chapter).run_card(name)
        if run.error:
            print(f"  SKIP {chapter}/{name}: {run.error}")
            failed += 1
            continue
        try:
            count = anim.to_gif(run.frames, target, render)
        except Exception as exc:  # noqa: BLE001
            print(f"  FAIL {chapter}/{name}: {type(exc).__name__}: {exc}")
            failed += 1
            continue
        size = target.stat().st_size
        print(f"  {target.name}  ({count} frames, {size // 1024} KB)")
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
