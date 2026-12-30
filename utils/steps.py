#!/usr/bin/env python3
"""Put the steps of each algorithm of a chapter in one picture, to look them over.

    python3 utils/steps.py mst

Writes ``build/steps/<chapter>_<algorithm>.png``. Uses the home page's input. A long run
is sampled evenly, and the number above each step says which one it is.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from matplotlib.font_manager import findfont  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from algoviz import anim, chapters  # noqa: E402
from utils.make_gifs import slug  # noqa: E402

MOST, COLUMNS, WIDTH, CAPTION = 24, 4, 400, 26


def sheet(frames, render):
    """One image with up to ``MOST`` of the steps, each below its number and caption."""
    steps, picked = zip(*anim.thin(list(enumerate(frames, 1)), MOST))
    font = ImageFont.truetype(findfont("DejaVu Sans"), 13)
    images = anim.pictures(picked, render)
    height = round(images[0].height * WIDTH / images[0].width)
    rows = -(-len(picked) // COLUMNS)
    page = Image.new("RGB", (COLUMNS * WIDTH, rows * (height + CAPTION)), "white")
    draw = ImageDraw.Draw(page)
    for i, (step, frame, image) in enumerate(zip(steps, picked, images)):
        x, y = i % COLUMNS * WIDTH, i // COLUMNS * (height + CAPTION)
        text = f"{step}/{len(frames)}  {frame['label'] or ''}"
        page.paste(image.resize((WIDTH, height)), (x, y + CAPTION))
        draw.rectangle((x, y, x + WIDTH - 1, y + height + CAPTION - 1), outline="#cbd5e1")
        draw.text((x + 8, y + 6), text[:52], fill="black", font=font)
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter", choices=chapters.names())
    parser.add_argument("-o", "--output", type=Path, default=ROOT / "build" / "steps")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    chapter = chapters.load(args.chapter)
    for name in chapter.algorithms:
        run, render = chapter.run_card(name)
        if run.error:
            raise SystemExit(f"{name}: {run.error}")
        target = args.output / f"{args.chapter}_{slug(name)}.png"
        sheet(run.frames, render).save(target)
        print(target)


if __name__ == "__main__":
    main()
