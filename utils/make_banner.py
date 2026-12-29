#!/usr/bin/env python3
"""Draw the site banner and the image shown when the site is shared.

    make banner

Both are made of small copies of the site's own figures, in the colours of
``algoviz/draw.py``, and each shows a real step of an algorithm.

Writes ``book/banner.png`` and, for dark mode, ``book/banner_dark.png``, both
2400 x 400. The site shows about 330 pixels' height of them, cropped to the
screen width, with the title box over the middle. So the drawings are faint,
and the top and bottom rows are placed to clear the box.

Also writes ``book/social.png``, 1200 x 630, the preview card that Reddit, Slack
and others show for a link. ``make build`` points every page at it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.patches import Ellipse, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algoviz.draw import (  # noqa: E402
    CHAIN,
    EDGE_IDLE,
    EDGE_PICK,
    IDLE,
    INK,
    MUTED,
    NODE_CURRENT,
    NODE_DONE,
    NODE_IDLE,
    NODE_OPEN,
    OUTLINE,
    color_for,
)

DPI = 100
# Size of one drawing, before scaling.
WIDTH, HEIGHT = 84, 50


def dark(color):
    """A colour as book/style.css shows the figures in dark mode:
    ``invert(0.92) hue-rotate(180deg)``."""
    inverted = 0.92 - 0.84 * np.array(to_rgb(color))
    turned = np.array([[-0.574, 1.430, 0.144],
                       [0.426, 0.430, 0.144],
                       [0.426, 1.430, -0.856]]) @ inverted
    return turned.clip(0, 1)


class Pen:
    """Draws one figure with its lower left corner at ``(x, y)``.

    ``ink`` turns a figure's colour into the one to draw. ``labels`` adds the
    numbers and names, which are too small to read in the banner. ``accent``
    is the only bright colour to keep; without it, all of them are kept.
    """

    def __init__(self, ax, x, y, scale=1, ink=to_rgb, labels=False, accent=None):
        self.ax, self.x, self.y, self.scale = ax, x, y, scale
        self.ink, self.labels, self.accent = ink, labels, accent

    def pick(self, color, idle):
        """``color``, or the grey ``idle`` if it is not the accent."""
        return color if self.accent in (None, color) else idle

    def at(self, x, y):
        return self.x + x * self.scale, self.y + y * self.scale

    def box(self, x, y, width, height, color, outline=True):
        self.ax.add_patch(Rectangle(
            self.at(x, y), width * self.scale, height * self.scale, zorder=2,
            facecolor=self.ink(color), linewidth=0.8 * self.scale ** 0.4,
            edgecolor=self.ink(OUTLINE if outline else color)))

    def circle(self, x, y, color, radius=6):
        self.ax.add_patch(Ellipse(
            self.at(x, y), 2 * radius * self.scale, 2 * radius * self.scale,
            zorder=2, facecolor=self.ink(color), edgecolor=self.ink(OUTLINE),
            linewidth=0.8 * self.scale ** 0.4))

    def line(self, start, end, color=EDGE_IDLE, width=0.9):
        (x0, y0), (x1, y1) = self.at(*start), self.at(*end)
        self.ax.plot([x0, x1], [y0, y1], color=self.ink(color), zorder=1,
                     linewidth=width * self.scale ** 0.4, solid_capstyle="butt")

    def text(self, x, y, text, color=INK, size=5.5, bold=False, **kwargs):
        if self.labels:
            self.ax.text(*self.at(x, y), text, color=color, zorder=3,
                         ha="center", va="center", fontfamily="Times New Roman",
                         fontsize=size * self.scale * 72 / DPI,
                         fontweight="bold" if bold else "normal", **kwargs)


def bars(pen, values, pointers):
    colors = {index: color_for(name) for name, index in pointers.items()}
    pen.line((-3, 0), (WIDTH + 1, 0), MUTED)
    for i, value in enumerate(values):
        pen.box(9.5 * i, 0, 7, 4 * value,
                pen.pick(colors.get(i, IDLE), IDLE), outline=False)
        pen.text(9.5 * i + 3.5, 4 * value + 3.5, value)
    for name, i in pointers.items():
        pen.text(9.5 * i + 3.5, 4 * values[i] + 9, name, color_for(name), 6, True)


def sorting(pen):
    """Selection sort: 5 is the smallest seen so far, at index m."""
    bars(pen, [1, 2, 3, 6, 5, 9, 8, 10, 7], {"i": 3, "m": 4, "j": 6})


def searching(pen):
    """Binary search for 7, on the step that finds it."""
    bars(pen, [1, 2, 3, 4, 5, 6, 7, 8, 9], {"lo": 5, "mid": 6, "hi": 7})


def hashing(pen):
    """Separate chaining with k mod 5, after inserting 12."""
    for slot, chain in enumerate([[5], [], [7, 12], [3], [9]]):
        x = 17 * slot
        pen.box(x, 35, 15, 11, NODE_CURRENT if 12 in chain else NODE_IDLE)
        pen.text(x + 7.5, 49.5, slot, MUTED, 5)
        for depth, key in enumerate(chain):
            y = 21 - 14 * depth
            pen.line((x + 7.5, y + 9), (x + 7.5, y + 14))
            pen.box(x + 1.5, y, 12, 9,
                    pen.pick(NODE_CURRENT if key == 12 else CHAIN, NODE_IDLE))
            pen.text(x + 7.5, y + 4.3, key, "white" if key == 12 else INK)


def network(pen, points, edges, colors, names, thick=()):
    """Circles joined by lines. ``edges`` maps a pair of nodes to its weight and
    ``thick`` maps some of those pairs to a colour."""
    points = [(6 + 72 * x, 7 + 37 * y) for x, y in points]
    for (a, b), weight in edges.items():
        picked = (a, b) in thick
        pen.line(points[a], points[b], thick[a, b] if picked else EDGE_IDLE,
                 2.2 if picked else 0.9)
        if weight is not None:
            (x0, y0), (x1, y1) = points[a], points[b]
            pen.text((x0 + x1) / 2, (y0 + y1) / 2, weight, MUTED, 5, bbox=dict(
                boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    for node, (point, name) in enumerate(zip(points, names)):
        color = pen.pick(colors.get(node, NODE_IDLE), NODE_IDLE)
        pen.circle(*point, color)
        pen.text(*point, name, INK if color == NODE_IDLE else "white", 6, True)


def tree(pen):
    """Searching a binary search tree for 4."""
    network(pen,
            [(.5, 1), (.22, .5), (.78, .5), (.05, 0), (.39, 0), (.61, 0), (.95, 0)],
            dict.fromkeys([(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]),
            {4: NODE_CURRENT}, [5, 3, 8, 2, 4, 6, 9])


GRAPH = [(0, .5), (.3, 1), (.3, 0), (.72, 1), (.72, 0), (1, .5)]
WEIGHTS = {(0, 1): 2, (0, 2): 5, (1, 3): 4, (1, 4): 6, (2, 4): 1, (3, 5): 3, (4, 5): 2}


def traversal(pen):
    """Depth-first search from A, visiting D with C and E still to come."""
    network(pen, GRAPH, dict.fromkeys(WEIGHTS),
            {0: NODE_DONE, 1: NODE_DONE, 3: NODE_CURRENT, 2: NODE_OPEN,
             4: NODE_OPEN}, "ABCDEF")


def shortest_path(pen):
    """Dijkstra from A: the edge C-E gives a shorter way to E than B-E."""
    network(pen, GRAPH, WEIGHTS,
            {0: NODE_DONE, 1: NODE_DONE, 2: NODE_DONE, 3: NODE_OPEN,
             4: NODE_CURRENT}, "ABCDEF",
            {(0, 1): EDGE_PICK, (0, 2): EDGE_PICK, (1, 3): EDGE_PICK,
             (2, 4): NODE_CURRENT})


# The banner's drawings, each with its one bright colour.
DRAWINGS = [(sorting, color_for("i")), (tree, NODE_CURRENT),
            (traversal, NODE_DONE), (hashing, NODE_CURRENT),
            (searching, color_for("mid")), (shortest_path, NODE_CURRENT)]


def canvas(width, height, background):
    """A blank figure measured in pixels."""
    fig = plt.figure(figsize=(width / DPI, height / DPI), dpi=DPI)
    fig.patch.set_facecolor(background)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(ROOT / "book" / name, dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"wrote book/{name}")


def render_banner(name, background, recolor, strength):
    """``strength`` is how far each colour stands out from the background."""
    def faint(color):
        return strength * np.array(recolor(color)) + (1 - strength) * paper

    paper = np.array(to_rgb(background))
    fig, ax = canvas(2400, 400, background)
    # Each row's height, how far it is shifted, and the drawing it starts with.
    # Every other row is shifted by half a gap, like a checkerboard.
    for y, shift, first in ((5, 0, 0), (116, 120, 2), (226, 0, 4), (338, 120, 1)):
        for column in range(10):
            draw, accent = DRAWINGS[(first + column) % len(DRAWINGS)]
            draw(Pen(ax, 240 * column + 18 + shift, y, ink=faint, accent=accent))
    save(fig, name)


def render_social():
    fig, ax = canvas(1200, 630, "white")
    ax.text(600, 505, "Algorithms Visualized", ha="center", va="center",
            fontsize=58, fontfamily="Georgia", fontweight="bold", color=INK)
    ax.text(600, 422, "Edit the code, watch the animation change", ha="center",
            va="center", fontsize=27, fontfamily="Georgia", color="#475569")
    panels = [("Sorting", sorting), ("Hashing", hashing), ("Trees", tree),
              ("Graphs", shortest_path)]
    for i, (title, draw) in enumerate(panels):
        x = 55 + 282 * i
        draw(Pen(ax, x + 3, 168, scale=2.8, labels=True))
        ax.text(x + 3 + 1.4 * WIDTH, 98, f"({'abcd'[i]}) {title}", ha="center",
                va="center", fontsize=19, fontfamily="Georgia", color="#475569")
    save(fig, "social.png")


def main():
    render_banner("banner.png", "#ffffff", to_rgb, 0.5)
    # The background is the site's dark page.
    render_banner("banner_dark.png", "#1c1917", dark, 0.5)
    render_social()


if __name__ == "__main__":
    main()
