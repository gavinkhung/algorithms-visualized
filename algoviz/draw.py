"""Matplotlib renderers, one per shape of data.

Each renderer reads a captured frame and infers what to draw from the local
variables. :func:`figure` closes the figure so pyplot does not keep every
frame alive.
"""

from __future__ import annotations

import functools
import hashlib
import importlib
import math
import warnings

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.text import Text

from .structs import GraphView, NodeView, TreeView, View

# "no-latex": the browser has no LaTeX install.
STYLE = ["science", "no-latex"]

# Registers the styles. scienceplots uses matplotlib APIs deprecated in 3.11.
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    importlib.import_module("scienceplots")


class CannotDraw(ValueError):
    """A step has nothing for the figure to draw. The message is for the reader."""


# The figures a chapter can choose from: name -> function. Filled by `figure`.
RENDERERS = {}


def figure(name, needs):
    """Make the function below into the figure called ``name``.

    The function takes one recorded step and returns a matplotlib figure. ``needs``
    is the type it draws, or several: ``list``, ``dict`` or a view. A run in which no
    variable ever holds one is an error, see :func:`check`.

    It runs inside STYLE without touching the global rcParams. Figures are saved
    outside the style so its ``savefig.bbox: tight`` does not crop them.
    """
    def register(render):
        if name in RENDERERS:
            raise ValueError(
                f"there is already a figure called {name!r}, "
                f"`{RENDERERS[name].__name__}`: give `{render.__name__}` another name")

        @functools.wraps(render)
        def wrapper(*args, **kwargs):
            with plt.style.context(STYLE):
                fig = render(*args, **kwargs)
                if not isinstance(fig, plt.Figure):
                    raise TypeError(f"`{render.__name__}` has to end with `return fig`")
                plt.close(fig)
                serif = list(plt.rcParams["font.serif"])
            # Fonts resolve at draw time, after the context has exited.
            for text in fig.findobj(Text):
                text.set_fontfamily(serif)
            return fig

        wrapper.needs = needs if isinstance(needs, tuple) else (needs,)
        RENDERERS[name] = wrapper
        return wrapper
    return register


PALETTE = [
    "#ef4444", "#3b82f6", "#f59e0b", "#10b981",
    "#8b5cf6", "#ec4899", "#14b8a6", "#f97316",
]
# Names the algorithms use together, in colours that are easy to tell apart.
NAME_COLORS = {
    "i": "#3b82f6", "x": "#3b82f6",
    "j": "#ec4899", "r": "#ec4899",
    "l": "#8b5cf6", "lo": "#8b5cf6",
    "m": "#f59e0b", "mid": "#f59e0b", "big": "#f59e0b",
    "h": "#10b981", "hi": "#10b981",
    "k": "#ef4444",
    "n": "#14b8a6", "N": "#14b8a6",
}
IDLE = "#cbd5e1"
MUTED = "#64748b"
# Dark text, and the outline of nodes and cells.
INK, OUTLINE = "#0f172a", "#334155"

# Rows reserved above the bars for pointer names.
POINTER_LANES = 3
# Largest font sizes (pt) for the numbers on bars and the pointer names.
VALUE_PT, POINTER_PT = 13, 15
# Smallest size (pt) for pointer names, however many bars there are.
MIN_POINTER_PT = 9
# A hash table's chain cells.
CHAIN = "#dbeafe"
# Chain cells shown per bucket before the rest collapse into "+N".
CHAIN_LANES = 6

# Integer locals that are not positions in a flat list.
VALUE_NAMES = {"v", "val", "value", "key", "pivot", "tmp", "temp", "target",
               "row", "col"}

# Indices into the scratch lists when there are any; otherwise into `A`.
SCRATCH_CURSORS = {"k", "t"}
# Locals giving the offset in `A` where a scratch list is drawn.
SCRATCH_ORIGINS = ("l", "lo")
# Pairs of locals that point at a row and a column of a 2D list, in priority
# order.
CELL_CURSORS = (("row", "col"), ("i", "j"), ("r", "c"), ("l", "r"))
# Longest text shown in full in a 2D list, and the most rows or columns.
LONG_CELL, MAX_CELLS = 8, 25

# Inches: the axes of a list below the main figure, and the gap above it.
LIST_HEIGHT, LIST_GAP = 2.067, 0.703


def _stacked(tall, below, top=0.28, bottom=0.224):
    """A figure with axes ``tall`` inches high above one for each height in
    ``below``.

    Returns ``(fig, ax, list_axes)``. ``top`` and ``bottom`` are the margins.
    """
    below = list(below)
    height = top + tall + sum(LIST_GAP + h for h in below) + bottom
    fig = plt.figure(figsize=(6.5, height))
    axes, y = [], height - top
    for h in (tall, *below):
        y -= h
        axes.append(fig.add_axes((0.02, y / height, 0.96, h / height)))
        y -= LIST_GAP
    return fig, axes[0], axes[1:]


def _hide_axes(ax, baseline=False):
    """Remove the ticks and frame, except for the bottom line if ``baseline``."""
    ax.set_xticks([])
    ax.set_yticks([])
    ax.minorticks_off()
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_visible(baseline)


def _inches(ax):
    """Width and height of the axes, before anything is drawn."""
    box, fig = ax.get_position(), ax.figure
    return box.width * fig.get_figwidth(), box.height * fig.get_figheight()


def color_for(name: str) -> str:
    """Stable colour for a variable name."""
    if name in NAME_COLORS:
        return NAME_COLORS[name]
    digest = int(hashlib.md5(name.encode()).hexdigest(), 16)
    return PALETTE[digest % len(PALETTE)]


def heights(values):
    """Bar heights; non-numeric and infinite slots count as 0.

    Floats, because matplotlib cannot take whole numbers past 2**31 in the
    browser.
    """
    return [float(v) if isinstance(v, (int, float)) and not isinstance(v, bool)
            and abs(v) != math.inf else 0 for v in values]


def number_text(value):
    """A number as text, without rounding noise such as 0.30000000000000004."""
    return f"{value:.14g}" if isinstance(value, float) else str(value)


def _dimensions(value):
    """How deeply lists are nested in ``value``: 1 for a flat list."""
    if not isinstance(value, list):
        return 0
    return 1 + max(map(_dimensions, value), default=0)


def is_grid(values):
    """True for a 2D list. A list of tuples counts as one."""
    return any(isinstance(v, (list, tuple)) for v in values)


def lists_in(loc):
    """The frame's lists by name. Raises for one that is too deep to draw."""
    lists = {k: v for k, v in loc.items() if isinstance(v, list)}
    for name, values in lists.items():
        if (depth := _dimensions(values)) > 2:
            raise CannotDraw(
                f"`{name}` is a {depth}D array. This visualization does not "
                "support arrays with 3 or more dimensions.")
    return lists


def check(run, name):
    """``run``, or only an error if the figure called ``name`` cannot draw it.

    Checked before playing, so that a download does not fail halfway.
    """
    if name in ("array", "tree"):
        try:
            for frame in run.frames:
                lists_in(frame["locals"])
        except CannotDraw as exc:
            return run._replace(frames=[], error=str(exc))
    needs = RENDERERS[name].needs
    held = [item for frame in run.frames for item in frame["locals"].items()]
    if held and not any(isinstance(value, needs) for _, value in held):
        wanted = " or ".join(
            f"`{t.__name__.removesuffix('View')}`" if issubclass(t, View)
            else f"a {t.__name__}" for t in needs)
        names = ", ".join(f"`{variable}`" for variable in sorted({k for k, _ in held}))
        return run._replace(frames=[], error=(
            f"The `{name}` figure needs {wanted}, but no variable holds one at any "
            f"`yield`. The variables there are {names}."))
    return run


def pick_arrays(loc):
    """Split the frame's lists into the primary one and ``{name: scratch}``.

    The list named ``A`` is primary if present. The rest are in alphabetical
    order.
    """
    lists = lists_in(loc)
    if not lists:
        raise CannotDraw("no list found in scope -- operate on `A`")
    primary = lists.pop("A" if "A" in lists else next(iter(lists)))
    return primary, dict(sorted(lists.items()))


def bars(ax, values, pointers, top, low=0, origin=0, span=None,
         lanes=POINTER_LANES):
    """Draw one row of bars with pointer names stacked above their index.

    ``top`` and ``low`` are the extremes the scale has to cover.
    ``origin`` shifts the row right; ``span`` fixes the x extent. ``lanes``
    is how many stacked pointer names there is room for.
    """
    n = len(values)
    span = n if span is None else span
    at = {}
    for name, idx in sorted(pointers.items()):
        at.setdefault(idx, []).append(name)

    hs = heights(values)
    colors = [color_for(at[x][0]) if x in at else IDLE for x in range(n)]
    ax.bar([origin + x for x in range(n)], hs, color=colors, zorder=2)

    # One font size per row, fitted to the longest label.
    slot = 1.0 / (span + 1.5)
    numbers = [str(v) for v in values
               if isinstance(v, (int, float)) and not isinstance(v, bool)]
    value_pt = _fit_pt(ax, max(numbers, key=len, default="0"), slot, VALUE_PT)
    pointer_pt = _fit_pt(ax, max(pointers, key=len, default="i"), slot, POINTER_PT)
    room = lanes
    if pointer_pt < MIN_POINTER_PT or any(len(names) > lanes for names in at.values()):
        # Names wider than a bar, or too many on one: smaller, in more lanes.
        pointer_pt = MIN_POINTER_PT
        room = lanes * POINTER_PT // MIN_POINTER_PT
        lane = _spread(ax, pointers, room, slot, pointer_pt)
    else:
        lane = {name: i for names in at.values() for i, name in enumerate(names)}

    # Fixed limits: index n stays visible and the view does not jump. Above
    # the tallest bar there is room for its number and the pointer names, and
    # below a negative one for its number, sized by the largest fonts rather
    # than this frame's.
    offset = top * 0.02
    axis_pt = _inches(ax)[1] * 72
    number_h = 1.2 * VALUE_PT / axis_pt
    lane_h = 1.2 * POINTER_PT / axis_pt
    bottom, footroom = (low - offset, number_h) if low < 0 else (0.0, 0.0)
    headroom = number_h + lanes * lane_h
    height = (top + offset - bottom) / (1 - headroom - footroom)
    floor = bottom - footroom * height
    ax.set_xlim(-0.75, span + 0.75)
    ax.set_ylim(floor, floor + height)

    for x, value in enumerate(values):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            above = value >= 0
            ax.text(origin + x, hs[x] + (offset if above else -offset),
                    str(value).replace("inf", "∞"), ha="center",
                    va="bottom" if above else "top", fontsize=value_pt)
        elif isinstance(value, str):
            ax.text(origin + x, offset, value, ha="center", va="bottom",
                    fontsize=VALUE_PT, fontweight="bold", parse_math=False,
                    color=colors[x] if x in at else INK)
    for idx, names in at.items():
        for name in names:
            row = lane[name]
            ax.text(origin + idx,
                    top + offset + height * (number_h + lane_h * lanes / room * row),
                    name,
                    ha="center", va="bottom", fontsize=pointer_pt,
                    fontweight="bold", color=color_for(name))

    _hide_axes(ax, baseline=True)


def _spread(ax, pointers, room, slot, size):
    """A lane for each pointer name, so that no two names overlap.

    ``slot`` is a bar's share of the axes width. A name keeps its alphabetical
    lane unless a name already there is too close, so it rarely moves.
    """
    bar_pt = slot * _inches(ax)[0] * 72
    lane = {}
    for i, name in enumerate(sorted(pointers)):
        def clear(row):
            return all(
                abs(pointers[name] - pointers[other]) * bar_pt
                > 0.62 * size * (len(name) + len(other)) / 2
                for other, taken in lane.items() if taken == row
            )

        rows = [(i + step) % room for step in range(room)]
        lane[name] = next(filter(clear, rows), rows[0])
    return lane


def _extremes(lists):
    """``(top, low)`` for :func:`bars`, so that all of ``lists`` share a scale.

    ``top`` is the largest magnitude, so all-negative lists still get a
    positive one.
    """
    shown = [h for values in lists for h in heights(values)]
    return max(map(abs, shown), default=1) or 1, min(shown, default=0)


def _index_locals(loc, limit):
    """Whole-number locals that could be positions in a list of ``limit``."""
    return {k: v for k, v in loc.items()
            if type(v) is int and k not in VALUE_NAMES and 0 <= v <= limit}


def _list_inches(values, least=LIST_HEIGHT):
    """Height of a list's axes: ``least``, or more for a tall table."""
    if not is_grid(values):
        return least
    return max(least, min(0.28 * (len(values) + 1), 6))


def _longest_flat(lists):
    """Length of the longest list that is drawn as bars."""
    return max((len(v) for v in lists if not is_grid(v)), default=0)


def _key(value):
    """A tree node as its key or keys; anything else as it is."""
    if isinstance(value, NodeView):
        keys = value.keys
        return keys[0] if len(keys) == 1 else ";".join(map(str, keys))
    return value


def _cell_text(value):
    value = _key(value)
    if value is None:
        return ""
    text = number_text(value).replace("inf", "∞") \
        if isinstance(value, float) else str(value)
    return text if len(text) <= LONG_CELL else text[:LONG_CELL - 1] + "…"


def _cells(loc, names):
    """The ``(row, column)`` pairs in the first of ``names`` that is in ``loc``."""
    found = next((loc[n] for n in names if isinstance(loc.get(n), (list, set))), ())
    return {v for v in found if isinstance(v, tuple) and len(v) == 2
            and all(type(x) is int for x in v)}


def grid(ax, rows, loc, labels=None):
    """Draw a 2D list as a table, one line per inner list.

    The sets that colour a graph's nodes also colour cells, if they hold
    ``(row, column)`` pairs. ``labels`` are names for the rows and columns.

    A pair from ``CELL_CURSORS`` points at a row and a column, and the cell
    where they meet is the current one. Only the part of a very large table
    around that cell is drawn, because each cell takes time.
    """
    rows = [row if isinstance(row, (list, tuple)) else [row] for row in rows]
    columns = max(map(len, rows))

    def known(name):
        return type(loc.get(name)) is int

    pair = next((p for p in CELL_CURSORS if all(map(known, p))), None) \
        or next((p for p in CELL_CURSORS if any(map(known, p))), (None, None))

    def visible(name, count):
        """The pointer's place among the rows or columns drawn, and those."""
        at = loc[name] if known(name) and 0 <= loc[name] < count else None
        start = max(0, min((at or 0) - MAX_CELLS // 2, count - MAX_CELLS))
        shown = range(start, min(count, start + MAX_CELLS))
        return None if at is None else at - start, shown

    row_at, shown_rows = visible(pair[0], len(rows))
    column_at, shown_columns = visible(pair[1], columns)
    parts = [f"{what} {shown[0]}–{shown[-1]} of {count}" for what, shown, count in (
        ("rows", shown_rows, len(rows)), ("columns", shown_columns, columns))
        if len(shown) < count]
    if parts:
        ax.set_title("showing " + ", ".join(parts), loc="right", fontsize=10,
                     pad=2, color=MUTED)

    texts = [[_cell_text(v) for v in rows[r][shown_columns.start:shown_columns.stop]]
             for r in shown_rows]
    longest = max((len(t) for row in texts for t in row), default=1)

    # In inches from the top left, with a strip for the pointer names.
    width, height = _inches(ax)
    strip = 0.3
    # A little short of the bottom, so the last border is not cut off.
    tall = min(0.45, (height - strip - 0.02) / len(shown_rows))
    wide = min((width - 2 * strip) / max(len(shown_columns), 1),
               max(tall, 0.62 * longest * VALUE_PT / 72 / 0.8))
    size = min(VALUE_PT, 0.6 * tall * 72, 0.8 * wide * 72 / (0.62 * max(longest, 1)))
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    done, opened = _cells(loc, DONE_SETS), _cells(loc, OPEN_SETS)
    for r, row in enumerate(texts):
        for c, text in enumerate(row):
            here = (r, c) == (row_at, column_at)
            x, y = strip + c * wide, strip + r * tall
            cell = (r + shown_rows.start, c + shown_columns.start)
            face = (NODE_CURRENT if here else NODE_DONE if cell in done
                    else NODE_OPEN if cell in opened else NODE_IDLE)
            ax.add_patch(plt.Rectangle(
                (x, y), wide, tall, linewidth=0.8, edgecolor=OUTLINE,
                facecolor=face))
            ax.text(x + wide / 2, y + tall / 2, text, ha="center",
                    va="center", fontsize=size, parse_math=False,
                    color=INK if face == NODE_IDLE else "white")

    def pointer(name, x, y, color=None):
        ax.text(x, y, name, ha="center", va="center", fontweight="bold",
                fontsize=_fit_pt(ax, name, strip / width, POINTER_PT),
                color=color or color_for(name))

    if labels:
        for r in shown_rows:
            pointer(labels[r], strip / 2, strip + (r - shown_rows.start + 0.5) * tall, MUTED)
        for c in shown_columns:
            pointer(labels[c], strip + (c - shown_columns.start + 0.5) * wide, strip / 2, MUTED)
    elif row_at is not None:
        pointer(pair[0], strip / 2, strip + (row_at + 0.5) * tall)
    if column_at is not None and not labels:
        pointer(pair[1], strip + (column_at + 0.5) * wide, strip / 2)
    _hide_axes(ax)


def _list_rows(axes, lists, pointers, loc, scale, span, origin=0):
    """Draw each of ``lists``, a ``{name: values}``, on its own axes.

    ``scale`` is from :func:`_extremes`. ``origin`` shifts the bars that still
    fit in ``span`` after it.
    """
    for ax, (name, values) in zip(axes, lists.items()):
        if is_grid(values):
            grid(ax, values, loc)
        else:
            fits = origin + len(values) <= span
            bars(ax, values, {k: v for k, v in pointers.items() if v <= len(values)},
                 *scale, origin=origin if fits else 0,
                 span=max(span, len(values)), lanes=len(SCRATCH_CURSORS))
        ax.set_title(name if name == "A" else f"{name}  (scratch)", fontsize=12,
                     loc="left", pad=8, color=MUTED)


@figure("array", needs=list)
def render_array(frame):
    """The primary array, with a row below for each other list.

    A flat list is drawn as bars and a 2D one as a table.
    """
    loc = frame["locals"]
    arr, scratch = pick_arrays(loc)
    # Every row counts, so the scale holds while values are only in a scratch
    # row.
    scale = _extremes([arr, *scratch.values()])
    if scratch:
        fig, ax, scratch_axes = _stacked(
            _list_inches(arr, 2.326), map(_list_inches, scratch.values()))
    else:
        fig, ax, scratch_axes = _stacked(_list_inches(arr, 3.822), (), 0.21, 0.168)

    longest = _longest_flat(scratch.values())
    if is_grid(arr):
        grid(ax, arr, loc)
        n = longest
        on_scratch = _index_locals(loc, n)
    else:
        n = len(arr)
        main = _index_locals(loc, n)
        on_scratch = {k: main.pop(k) for k in SCRATCH_CURSORS & main.keys()
                      if longest}
        bars(ax, arr, main, *scale)
    origin = next((loc[k] for k in SCRATCH_ORIGINS if type(loc.get(k)) is int), 0)
    _list_rows(scratch_axes, scratch, on_scratch, loc, scale, n, origin)
    return fig


# --------------------------------------------------------------------------
# graphs
# --------------------------------------------------------------------------

# Local names the graph renderer recognises, in priority order.
DONE_SETS = ("visited", "reached", "done", "in_tree", "ordering")
OPEN_SETS = ("frontier", "not_visited", "all_prereqs_met", "queue", "stack",
             "on_stack")
CURSORS = ("node", "current", "take_next", "u")
EDGE_SETS = ("MST_edges", "tree_edges", "path", "chosen")
# The edge currently being examined.
EDGE_CURSORS = ("edge",)
DIST_MAPS = ("dist", "distance", "d")
PRED_MAPS = ("pred", "parent", "prev")

NODE_DONE = "#10b981"
NODE_OPEN = "#f59e0b"
NODE_CURRENT = "#ef4444"
NODE_IDLE = "#e2e8f0"
# The value a tree is searched for.
NODE_TARGET = "#3b82f6"
EDGE_IDLE = "#94a3b8"
EDGE_PICK = INK
EDGE_CURRENT = NODE_CURRENT


def _as_membership(value):
    """Coerce a set/list/dict local into a membership set, or None."""
    if isinstance(value, (set, frozenset)):
        return set(value)
    if isinstance(value, (list, tuple)):
        return {v for v in value if isinstance(v, (str, int, float))}
    if isinstance(value, dict):
        return set(value.keys())
    return None


def _find_graph(loc):
    """``(graph, removed_edges)``.

    With two graphs in scope (one a copy being emptied, as in Kahn's
    algorithm), the fuller one is drawn and edges missing from the other are
    returned as removed.
    """
    graphs = [v for v in loc.values() if isinstance(v, GraphView)]
    if not graphs:
        return None, set()
    full = max(graphs, key=lambda g: len(g.edges))
    live = min(graphs, key=lambda g: len(g.edges))
    kept = {(u, v) for u, v, _ in live.edges}
    removed = {(u, v) for u, v, _ in full.edges} - kept
    return full, removed


def _edge_key(item, directed):
    """An edge-ish value's two ends, in order only if the graph is directed."""
    if isinstance(item, (tuple, list)) and len(item) >= 2:
        return tuple(item[:2]) if directed else frozenset(item[:2])
    return None


# Largest node diameter in pixels.
MAX_GRAPH_NODE_PX = 44
# Longest node name that fits inside its circle, and longest shown in full.
SHORT_NAME, LONG_NAME = 3, 16


def _name_px(node_px):
    """Font size (px) of the node names; 18 px is 13 pt."""
    return min(18, 0.45 * node_px)


def _shown_name(node):
    name = str(node)
    return name if len(name) <= LONG_NAME else name[:LONG_NAME - 1] + "…"


def _graph_view(ax, positions, label_below):
    """Fit the graph to the axes and return the node diameter in pixels.

    Margins leave room for half a node or a name longer than one and, if
    shown, the distance labels.
    """
    w, h = (side * ax.figure.dpi for side in _inches(ax))
    pts = list(positions.values())
    if not pts:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        return MAX_GRAPH_NODE_PX
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    xspan = (max(xs) - min(xs)) or 1.0
    yspan = (max(ys) - min(ys)) or 1.0
    below = 24 if label_below else 0
    longest = max(len(_shown_name(n)) for n in positions)

    def scales(node):
        top = node / 2 + 6
        mx = max(top, 0.62 * longest * _name_px(node) / 2 + 6)
        return (w - 2 * mx) / xspan, (h - top - (top + below)) / yspan, mx, top

    # Node size comes from the closest pair of nodes.
    sx, sy, _, _ = scales(MAX_GRAPH_NODE_PX)
    closest = min(
        (((a[0] - b[0]) * sx) ** 2 + ((a[1] - b[1]) * sy) ** 2) ** 0.5
        for i, a in enumerate(pts) for b in pts[i + 1:]
    ) if len(pts) > 1 else MAX_GRAPH_NODE_PX
    node = max(12.0, min(MAX_GRAPH_NODE_PX, 0.62 * closest))
    sx, sy, mx, top = scales(node)
    ax.set_xlim(min(xs) - mx / sx, max(xs) + mx / sx)
    ax.set_ylim(min(ys) - (top + below) / sy, max(ys) + top / sy)
    return node


@figure("graph", needs=GraphView)
def render_graph(frame):
    """Draw a graph, styled from the frame's locals.

    Sets like ``visited`` and ``frontier`` colour nodes, ``dist`` labels
    them, and ``pred`` or ``MST_edges`` highlight edges.
    """
    loc = frame["locals"]
    graph, removed = _find_graph(loc)
    if graph is None:
        raise CannotDraw("no Graph in scope -- build one with `Graph(...)`")

    pos = graph.positions
    done = next((_as_membership(loc[n]) for n in DONE_SETS if n in loc), None) or set()
    opened = next((_as_membership(loc[n]) for n in OPEN_SETS if n in loc), None) or set()
    current = next((loc[n] for n in CURSORS
                    if isinstance(loc.get(n), (str, int)) and loc[n] in pos),
                   None)
    dist = next((loc[n] for n in DIST_MAPS
                 if n in loc and isinstance(loc[n], dict)), None)
    pred = next((loc[n] for n in PRED_MAPS
                 if n in loc and isinstance(loc[n], dict)), None)

    directed = graph.directed
    picked = set()
    for name in EDGE_SETS:
        value = loc.get(name)
        if isinstance(value, (set, frozenset, list, tuple)):
            for item in value:
                key = _edge_key(item, directed)
                if key:
                    picked.add(key)
    # Beside a tree's edge list, `parent` is a union-find table, not a path.
    if pred and not any(n in loc for n in ("MST_edges", "tree_edges")):
        for child, parent in pred.items():
            if parent is not None and parent in pos and child in pos:
                picked.add(_edge_key((parent, child), directed))

    # Ignore a stale `edge` from a previous node's loop.
    edge = next((loc[n] for n in EDGE_CURSORS if n in loc), None)
    looking = _edge_key(edge, directed)
    if looking and current is not None and edge[0] != current:
        looking = None

    # A table goes below. With one row for each node, it gets their names.
    tables = {k: v for k, v in sorted(lists_in(loc).items()) if is_grid(v) and all(
        isinstance(row, list) for row in v)}
    # Set before measuring; node sizes depend on the axes size.
    fig, ax, below = _stacked(4.9, map(_list_inches, tables.values()), 0.05, 0.05)
    for table_ax, (name, rows) in zip(below, tables.items()):
        square = all(len(row) == len(graph.nodes) for row in [rows, *rows])
        grid(table_ax, rows, loc, list(map(str, graph.nodes)) if square else None)
        table_ax.set_title(name, fontsize=12, loc="left", pad=8, color=MUTED)
    node_px = _graph_view(ax, pos, label_below=dist is not None)
    node_pt = node_px * 72.0 / ax.figure.dpi
    # The site shows figures at about 75% size, and at half size on a phone.
    small_pt = max(9.0, min(13.0, node_pt * 0.41))

    # One LineCollection per edge style and one scatter for all nodes, for
    # speed.
    styles = {}
    # An unweighted graph has weight 1 throughout.
    weighted = any(w != 1 for _, _, w in graph.edges)
    pairs = {(u, v) for u, v, _ in graph.edges}
    placed = []     # where the weights are
    for src, dst, weight in graph.edges:
        if src not in pos or dst not in pos:
            continue
        x0, y0 = pos[src]
        x1, y1 = pos[dst]
        key = _edge_key((src, dst), directed)
        chosen = key in picked
        hot = key == looking
        gone = (src, dst) in removed
        color = EDGE_CURRENT if hot else EDGE_PICK if chosen else EDGE_IDLE
        style = (color, 2.4 if (chosen or hot) else 1.0, ":" if gone else "-")
        styles.setdefault(style, []).append([(x0, y0), (x1, y1)])
        if directed:
            ax.annotate(
                "", xy=(x1, y1), xytext=(x0, y0), zorder=1,
                annotation_clip=True,
                arrowprops=dict(
                    arrowstyle="-|>", shrinkA=node_pt / 2 + 1,
                    shrinkB=node_pt / 2 + 1,
                    color=color,
                    # Wider than the line it ends.
                    mutation_scale=20 if (chosen or hot) else 13,
                    linewidth=0),
            )
        if weighted and not gone:
            # Under the nodes, so a node label wins any overlap.
            # Edges both ways share one line, so each weight sits by its own
            # arrowhead.
            along = 0.68 if (dst, src) in pairs else 0.5
            # Off the middle if another weight is already there.
            for along in (along, 0.35, 0.65):
                spot = ax.transData.transform(
                    (x0 + (x1 - x0) * along, y0 + (y1 - y0) * along))
                if all(math.dist(spot, other) > 1.6 * small_pt for other in placed):
                    break
            placed.append(spot)
            ax.text(x0 + (x1 - x0) * along, y0 + (y1 - y0) * along,
                    number_text(weight),
                    fontsize=small_pt, ha="center", va="center", zorder=1.5,
                    color=MUTED,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white",
                              ec="none", alpha=0.85))

    for (color, width, dash), segments in styles.items():
        ax.add_collection(LineCollection(
            segments, colors=color, linewidths=width, linestyles=dash,
            # Highlighted edges on top, where two directions share a line.
            zorder=1.1 if width > 1 else 1))

    xs, ys, faces = [], [], []
    for node in graph.nodes:
        if node not in pos:
            continue
        x, y = pos[node]
        if node == current:
            face = NODE_CURRENT
        elif node in done:
            face = NODE_DONE
        elif node in opened and not (
            dist is not None and dist.get(node) == float("inf")
        ):
            # Open but at distance infinity means not yet discovered.
            face = NODE_OPEN
        else:
            face = NODE_IDLE
        xs.append(x)
        ys.append(y)
        faces.append(face)
        name = _shown_name(node)
        inside = len(name) <= SHORT_NAME
        # A longer name runs past its circle, so it gets a strip to sit on.
        ax.text(x, y, name, ha="center", va="center", zorder=4,
                fontsize=_name_px(node_px) * node_pt / node_px, fontweight="bold",
                color="white" if inside and face != NODE_IDLE else INK,
                bbox=None if inside else dict(boxstyle="round,pad=0.12",
                                              fc="white", ec="none", alpha=0.85))
        if dist is not None and node in dist:
            value = dist[node]
            shown = "∞" if value == float("inf") else number_text(value)
            # Offset in points because the marker size is in points.
            ax.annotate(shown, (x, y), xytext=(0, -(node_pt / 2 + 2)),
                        textcoords="offset points", ha="center",
                        va="top", zorder=4, fontsize=small_pt,
                        color=INK, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.08", fc="white",
                                  ec="none", alpha=0.85))
    ax.scatter(xs, ys, s=node_pt ** 2, zorder=2, c=faces,
               edgecolors=OUTLINE, linewidths=1.0)

    _hide_axes(ax)
    return fig


# --------------------------------------------------------------------------
# trees
# --------------------------------------------------------------------------


# Locals that name the current tree node, in priority order.
TREE_CURSORS = ("node", "cur", "current")


def _tree_cursor(loc):
    """Identity of the node the algorithm is at, or None."""
    for name in TREE_CURSORS:
        value = loc.get(name)
        if isinstance(value, NodeView):
            return value.id
    return None


def _find_tree(loc):
    """Root of the Tree in scope, else the first Node, else None."""
    for value in loc.values():
        if isinstance(value, TreeView):
            return value.root
    for value in loc.values():
        if isinstance(value, NodeView):
            return value
    return None


def _place(node, depth, counter, out):
    """Lay out nodes by in-order position and depth; return the node's x.

    Nodes with three or more children, or room for only one, are centred over them.
    """
    if node is None:
        return None
    kids = node.children
    if sum(c is not None for c in kids) > 2 or (len(kids) == 1 and kids[0]):
        xs = [_place(c, depth + 1, counter, out) for c in kids]
        xs = [x for x in xs if x is not None]
        x = (xs[0] + xs[-1]) / 2
    else:
        _place(kids[0] if kids else None, depth + 1, counter, out)
        x = counter[0]
        counter[0] += 1
        for child in kids[1:]:
            _place(child, depth + 1, counter, out)
    out.append((node, x, depth))
    return x


def _node_lists(loc):
    """The frame's lists in alphabetical order, with nodes as their keys."""
    return {name: [_key(v) for v in values]
            for name, values in sorted(lists_in(loc).items())}


def tree_layout(frames):
    """``(levels, lists)``: the levels in a run's deepest tree, and the height
    each of its lists needs. With it, :func:`render_tree` keeps one size."""
    def levels(node):
        if node is None:
            return 0
        return 1 + max(map(levels, node.children), default=0)

    lists = {}
    for frame in frames:
        for name, value in frame["locals"].items():
            if isinstance(value, list):
                lists[name] = max(lists.get(name, 0), _list_inches(value))
    return max((levels(_find_tree(f["locals"])) for f in frames), default=0), lists


@figure("tree", needs=(TreeView, NodeView))
def render_tree(frame, highlight=(), layout=(0, {})):
    """Draw a binary or 2-3 tree, with a row below for each list.

    The ``node`` local is drawn as the current node. ``highlight`` is a set
    of keys to mark, such as a search target. ``layout`` is the run's
    :func:`tree_layout`, so every frame has the same height: a list that does
    not exist yet has an empty row.
    """
    loc = frame["locals"]
    root = _find_tree(loc)
    cursor = _tree_cursor(loc)

    placed = []
    counter = [0]
    _place(root, 0, counter, placed)
    levels = 1 + max((depth for _, _, depth in placed), default=0)
    # Taller for a deep tree, so its nodes stay big enough to read.
    deepest, reserved = layout
    levels = max(levels, deepest)
    tree_height = max(4.6, 0.4 * levels)
    found = _node_lists(loc)
    lists = {name: found.get(name, []) for name in sorted({*reserved, *found})}
    margin = 0.02 * tree_height
    below = [max(reserved.get(name, 0), _list_inches(values))
             for name, values in lists.items()]
    fig, ax, list_axes = _stacked(tree_height - 2 * margin, below, margin,
                                  0.224 if lists else margin)
    span = max(counter[0], _longest_flat(lists.values()))
    _list_rows(list_axes, lists, _index_locals(loc, span), loc,
               _extremes(lists.values()), span)

    if not placed:
        ax.text(0.5, 0.5, "(empty tree)", ha="center", va="center",
                transform=ax.transAxes, color=MUTED, fontsize=11)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    else:
        slots = max(counter[0], 1)
        labels = [";".join(map(str, n.keys)) for n, _, _ in placed]
        noted = any(n.meta.get("note") is not None for n, _, _ in placed)
        rows = {}
        for _, x, depth in placed:
            rows.setdefault(depth, []).append(x)
        # Fewest slots between neighbours on each level.
        gaps = {depth: min((b - a for a, b in zip(sorted(xs), sorted(xs)[1:])),
                           default=slots)
                for depth, xs in rows.items()}
        node_px, slot_px, note_pt = _tree_sizes(
            ax, slots, levels, noted, min(gaps.values()))
        px_to_pt = 72.0 / ax.figure.dpi
        node_pt = node_px * px_to_pt
        widest = node_px

        for node, x, depth in placed:
            for child in node.children:
                if child is None:
                    continue
                cx, cd = next(((px, pd) for n, px, pd in placed if n is child),
                              (None, None))
                if cx is not None:
                    ax.plot([x, cx], [-depth, -cd], color=EDGE_IDLE,
                            linewidth=1.2, zorder=1)
        for (node, x, depth), label in zip(placed, labels):
            keys = node.keys
            marked = any(k in highlight for k in keys)
            face = node.meta.get("color")
            if face is None:
                if cursor is not None and node.id == cursor:
                    face = NODE_CURRENT
                elif marked:
                    face = NODE_TARGET
                else:
                    face = NODE_IDLE
            # Several keys or a long one get a box that fits the text.
            boxed = len(keys) > 1 or len(label) > 3
            font_px = _label_px(label, node_px,
                                gaps[depth] * slot_px if boxed else None)
            if boxed:
                widest = max(widest, _box_em(label) * font_px)
            else:
                ax.scatter([x], [-depth], s=node_pt ** 2, zorder=2, color=face,
                           edgecolors=OUTLINE, linewidths=1.0)
            ax.text(x, -depth, label, ha="center", va="center", zorder=3,
                    fontsize=font_px * px_to_pt, fontweight="bold",
                    color="white" if face != NODE_IDLE else INK,
                    bbox=dict(boxstyle="square,pad=0.5", fc=face,
                              ec=OUTLINE, lw=1.0) if boxed else None)
            note = node.meta.get("note")
            if note is not None:
                # Offset in points so the note clears the node at any scale.
                ax.annotate(str(note), (x, -depth),
                            xytext=(0, node_pt / 2 + 1),
                            textcoords="offset points", ha="center",
                            va="bottom", fontsize=note_pt, color=MUTED,
                            zorder=3)
        # One slot per in-order position, one band per level. Nodes can be
        # wider than a slot, so the outer ones may need more room.
        side = max(0.5, 0.55 * widest / slot_px)
        ax.set_xlim(-side, slots - 1 + side)
        ax.set_ylim(-(levels - 1) - 0.5, 0.5 + (0.25 if noted else 0))

    _hide_axes(ax)
    return fig


def heap_tree(frame):
    """The step, with the heap in ``A`` added as a tree.

    The heap is the first ``n`` values of ``A``, or all of them without an ``n``.
    ``x`` is the position of the current node.
    """
    loc = frame["locals"]
    values = loc.get("A", [])
    size = min(loc.get("n", len(values)), len(values))

    def node(x):
        return None if x >= size else NodeView(
            id=x, keys=[values[x]], children=[node(2 * x + 1), node(2 * x + 2)], meta={})

    at = NodeView(id=loc.get("x"), keys=[], children=[], meta={})
    return {**frame, "locals": {**loc, "tree": TreeView(node(0)), "node": at}}


@figure("heap", needs=list)
def render_heap(frame, **more):
    """Draw the heap in ``A`` as a tree, with ``A`` itself below."""
    return render_tree(heap_tree(frame), **more)


def calls_tree(frame):
    """The step, with the tree of its recursive calls in place of any other."""
    tree, node = frame["calls"]
    return {**frame, "locals": {
        name: value for name, value in frame["locals"].items()
        if name == "A" or type(value) is int and name not in SCRATCH_CURSORS
    } | {"tree": tree, "node": node}}


@figure("calls", needs=list)
def render_calls(frame, **more):
    """Draw the recursive calls so far as a tree, with ``A`` below."""
    return render_tree(calls_tree(frame), **more)


# Largest node diameter in pixels.
MAX_NODE_PX = 46


def _tree_sizes(ax, slots, levels, noted, gap):
    """``(node diameter px, slot width px, note font pt)`` that fit the tree.

    ``gap`` is the fewest slots between two nodes on the same level; nodes on
    different levels may share a column.
    """
    dpi = ax.figure.dpi
    width_px, height_px = (side * dpi for side in _inches(ax))
    bands = levels + (0.25 if noted else 0)
    slot_px = width_px / slots
    node_px = min(MAX_NODE_PX, 0.82 * gap * slot_px,
                  (0.55 if noted else 0.7) * height_px / bands)
    note_pt = max(_label_px("00", node_px) * 0.8 * 72.0 / dpi, 8.5)
    return node_px, slot_px, note_pt


def _box_em(label):
    """Width of a boxed label in ems, with half an em of padding each side.

    A bold digit is about 0.62 em wide.
    """
    return 0.62 * len(label) + 1


def _label_px(label, node_px, box_px=None):
    """Largest font size (px) that fits ``label`` inside the node, or in a box
    up to ``box_px`` wide."""
    if box_px is None:
        width = 0.85 * node_px / (0.62 * max(len(label), 2))
    else:
        width = 0.9 * box_px / _box_em(label)
    return min(0.48 * node_px, width)


# --------------------------------------------------------------------------
# hash tables
# --------------------------------------------------------------------------


@figure("buckets", needs=list)
def render_buckets(frame):
    """Draw a hash table's ``buckets``.

    A list of lists is drawn as separate chaining, a flat list as linear
    probing. ``item`` marks the chain entry being compared.
    """
    loc = frame["locals"]
    buckets = loc.get("buckets")
    if not isinstance(buckets, list):
        raise CannotDraw("no `buckets` list in scope")

    chained = any(isinstance(b, list) for b in buckets)
    n = max(len(buckets), 1)
    probe = next((loc[k] for k in ("b", "idx", "slot")
                  if isinstance(loc.get(k), int)), None)

    # Fixed size per strategy so the figure does not resize mid-run.
    fig, ax = plt.subplots(figsize=(6.8, 3.8 if chained else 1.8))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.04)
    ax.set_xlim(-0.6, n - 0.4)
    slot_w, cell_w = 0.84, 0.72

    def fit(text, width, base):
        """Font that keeps ``text`` inside a cell ``width`` data units wide."""
        return _fit_pt(ax, text, width / n, base)

    # One font size for the table, fitted to the longest entry.
    entries = [str(v) for b in buckets
               for v in (b if isinstance(b, list) else [b]) if v is not None]
    widest = max(entries + [f"+{len(entries)}"], key=len)
    slot_pt = fit(widest, slot_w, 12)
    cell_pt = fit(widest, cell_w, 11)

    for i, bucket in enumerate(buckets):
        hot = (probe == i)
        ax.add_patch(plt.Rectangle(
            (i - slot_w / 2, 0.1), slot_w, 0.7, zorder=2,
            facecolor=NODE_CURRENT if hot else NODE_IDLE,
            edgecolor=OUTLINE, linewidth=0.9))
        # Index labels go above when chains hang below.
        ax.text(i, 0.88 if chained else -0.12, str(i), ha="center",
                va="bottom" if chained else "top",
                fontsize=fit(str(i), slot_w, 10), color=MUTED)

        if chained:
            items = bucket if isinstance(bucket, list) else []
            # Equal entries look the same, so all of them are marked.
            marked = [j for j, v in enumerate(items) if hot and v == loc.get("item")]
            for depth, (text, index) in enumerate(_fold(items, max(marked, default=None))):
                y = -0.5 - depth * 0.62
                more = index is None
                here = index in marked
                ax.add_patch(plt.Rectangle(
                    (i - cell_w / 2, y), cell_w, 0.5, zorder=2,
                    facecolor=NODE_CURRENT if here
                    else "white" if more else CHAIN,
                    edgecolor=OUTLINE, linewidth=0.8,
                    linestyle=":" if more else "-"))
                ax.text(i, y + 0.25, text, ha="center", va="center",
                        fontsize=cell_pt, zorder=3,
                        color="white" if here
                        else MUTED if more else INK)
                top_y = 0.1 if depth == 0 else y + 0.62
                ax.plot([i, i], [top_y, y + 0.5], color=EDGE_IDLE,
                        linewidth=1.0, zorder=1)
        else:
            text = "" if bucket is None else str(bucket)
            ax.text(i, 0.45, text, ha="center", va="center",
                    fontsize=slot_pt, zorder=3,
                    color="white" if hot else INK)

    if chained:
        ax.set_ylim(-0.5 - 0.62 * (CHAIN_LANES - 1) - 0.12, 1.25)
    else:
        ax.set_ylim(-0.5, 0.95)
    _hide_axes(ax)
    return fig


def _fold(items, at):
    """``(text, index)`` for each cell of a chain, at most ``CHAIN_LANES``.

    The ends of a long chain collapse into "+N" cells, whose index is None,
    keeping entry ``at`` visible.
    """
    cells = [(str(v), i) for i, v in enumerate(items)]
    if len(cells) <= CHAIN_LANES:
        return cells
    room = CHAIN_LANES - 1
    if at is None or at < room:
        return cells[:room] + [(f"+{len(cells) - room}", None)]
    after = len(cells) - 1 - at
    first = at + 1 - (room - 1 if after else room)
    tail = [(f"+{after}", None)] if after else []
    return [(f"+{first}", None)] + cells[first:at + 1] + tail


def _fit_pt(ax, text, fraction, base):
    """Font size (pt), at most ``base``, fitting ``text`` in ``fraction`` of
    the axes width."""
    dpi = ax.figure.dpi
    room_px = 0.9 * fraction * _inches(ax)[0] * dpi
    need_em = 0.62 * max(len(text), 1)
    return min(base, room_px / need_em * 72.0 / dpi)


def renderer(figure, frames=(), highlight=()):
    """A function that draws one frame as ``figure``, a key of RENDERERS.

    ``frames`` is the whole run, and ``highlight`` a set of values to mark. Only
    the figures that draw a tree use them.
    """
    if figure == "heap":
        frames = [heap_tree(frame) for frame in frames]
    if figure == "calls":
        frames = [calls_tree(frame) for frame in frames]
    if figure in ("tree", "heap", "calls"):
        return functools.partial(
            RENDERERS[figure], highlight=highlight, layout=tree_layout(frames))
    return RENDERERS[figure]


def array_never_changed(frames, original):
    """Warn when a sort fills another list instead of reordering `A`.

    Fires only if `A` never changes and another list ends as a reordering of
    it, so read-only searches and already-sorted input do not trigger it.
    """
    baseline = list(original)
    for frame in frames:
        try:
            arr, _ = pick_arrays(frame["locals"])
        except ValueError:
            return None
        if arr != baseline:
            return None

    arr, scratch = pick_arrays(frames[-1]["locals"])
    for name, values in scratch.items():
        try:
            rearranged = sorted(values) == sorted(arr) and values != arr
        except TypeError:  # it still has empty slots
            continue
        if rearranged:
            return (
                f"`A` was never modified; you appear to be building `{name}` "
                f"instead. The animation follows `A`, so modify it in place (or "
                f"rename `{name}` to `A`)."
            )
    return None
