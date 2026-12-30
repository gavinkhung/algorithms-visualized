"""Shortest paths."""

from algoviz import draw, ui
from algoviz.chapter import Box, Card, Chapter, Graphs, Slider, start_node
from pseudocode.shortest_path import (
    bellman_ford,
    bfs_unweighted,
    dijkstra,
    floyd_warshall,
)


def warn(name, frames, args):
    if name == "Dijkstra" and any(edge.weight < 0 for edge in args[0].edges):
        return (
            "Dijkstra's algorithm needs non-negative weights, so these "
            "distances may be wrong. Compare them with `Bellman-Ford`."
        )


def readout(frame):
    loc = frame["locals"]
    # Floyd–Warshall's table is in the figure.
    if "D" in loc:
        return None
    shown = [ui.mapping(loc.get("dist"), label="dist")]
    # Bellman-Ford keeps no list of settled nodes.
    if "ordering" in loc:
        shown.append(ui.ordered_list(loc["ordering"], label="settled"))
    return ui.mo.vstack(shown)


CHAPTER = Chapter(
    algorithms={
        "Dijkstra": dijkstra,
        "Bellman-Ford": bellman_ford,
        "BFS (Unweighted)": bfs_unweighted,
        "Floyd-Warshall": floyd_warshall,
    },
    figure="graph",
    source=Graphs(Slider(3, 8, 8)),
    options={"start": Box("A", "source")},
    args=lambda name, graph, options: (graph, start_node(graph, options["start"])),
    key={
        "current": draw.NODE_CURRENT,
        "waiting": draw.NODE_OPEN,
        "settled": draw.NODE_DONE,
        "best path so far": draw.EDGE_PICK,
    },
    readout=readout,
    warn=warn,
    cards={"Bellman-Ford": Card(kind="dag (negative)"), "Floyd-Warshall": Card(5)},
)
