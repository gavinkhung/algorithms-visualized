#!/usr/bin/env python3
"""Put the steps of each algorithm of a chapter in one picture, to look them over.

    python3 utils/steps.py mst

Writes ``build/steps/<chapter>_<algorithm>.png`` for the home page's input,
``..._page.png`` for the one the chapter's page starts with, and a smaller one for each
end of a slider, such as ``..._n_12.png``. A long run is sampled evenly, and the number
above each step says which one it is.
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from matplotlib.font_manager import findfont  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from algoviz import anim, chapters  # noqa: E402
from utils.make_gifs import slug  # noqa: E402
from utils.validate import settings  # noqa: E402

# The most steps in a picture, and in one for the end of a slider.
MOST, FEW = 24, 8
COLUMNS, WIDTH = 4, 400


def sheet(frames, render, most=MOST):
    """One image with up to ``most`` of the steps, each below its number and caption."""
    steps, picked = zip(*anim.thin(list(enumerate(frames, 1)), most))
    texts = [textwrap.wrap(f"{step}/{len(frames)}  {frame['label'] or ''}", 52)
             for step, frame in zip(steps, picked)]
    caption = 10 + 16 * max(map(len, texts))
    font = ImageFont.truetype(findfont("DejaVu Sans"), 13)
    images = anim.pictures(picked, render)
    height = round(images[0].height * WIDTH / images[0].width)
    rows = -(-len(picked) // COLUMNS)
    page = Image.new("RGB", (COLUMNS * WIDTH, rows * (height + caption)), "white")
    draw = ImageDraw.Draw(page)
    for i, (text, image) in enumerate(zip(texts, images)):
        x, y = i % COLUMNS * WIDTH, i // COLUMNS * (height + caption)
        page.paste(image.resize((WIDTH, height)), (x, y + caption))
        draw.rectangle((x, y, x + WIDTH - 1, y + height + caption - 1), outline="#cbd5e1")
        draw.text((x + 8, y + 6), "\n".join(text), fill="black", font=font)
    return page


def page_runs(chapter, name):
    """``(ending for the file's name, run, render)`` for the page's first input, and for
    each end of a slider."""
    source, card = chapter.source, chapter.cards.get(name, chapter.card)
    (size, first), *_ = settings(chapter)
    for n, options in settings(chapter):
        moved = dict(({"n": n} | options).items() - ({"n": size} | first).items())
        # Some algorithms refuse the kind of input that the page starts with.
        for kind in (source.first, card.kind or source.first):
            run, render = chapter.run(
                name, chapter.sources[name], source.example(kind, n), kind, options)
            if not run.error:
                break
        yield "_".join(f"{key}_{value}" for key, value in moved.items()) or "page", run, render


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
        for ending, run, render in page_runs(chapter, name):
            if run.error:
                print(f"{name}, {ending}: {run.error}")
                continue
            target = args.output / f"{args.chapter}_{slug(name)}_{ending}.png"
            sheet(run.frames, render, MOST if ending == "page" else FEW).save(target)
            print(target)


if __name__ == "__main__":
    main()
