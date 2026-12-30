"""Minimum spanning trees."""

from algoviz import draw, ui
from algoviz.chapter import Box, Chapter, Graphs, Slider, start_node
from pseudocode.mst import kruskal, maximum, prim


def args(name, graph, options):
    if graph.directed:
        raise ValueError("Minimum spanning trees are defined for undirected graphs. "
                         "Pick a shape other than `dag` or `directed`.")
    # The other algorithms have no start node.
    return graph, start_node(graph, options["start"]) if name == "Prim" else graph.nodes[0]


def readout(frame):
    picked = frame["locals"].get("MST_edges") or []
    labels = [f"{e[0]}-{e[1]}({draw.number_text(e[2])})" if len(e) > 2
              else f"{e[0]}-{e[1]}" for e in picked]
    total = sum(e[2] for e in picked if len(e) > 2)
    return ui.mo.vstack([
        ui.ordered_list(labels, label="tree so far"),
        ui.mo.md(f"**total weight:** `{draw.number_text(total)}`"),
    ])


CHAPTER = Chapter(
    algorithms={"Prim": prim, "Kruskal": kruskal, "Worst-Case Spanning Tree": maximum},
    figure="graph",
    source=Graphs(Slider(3, 12, 9)),
    options={"start": Box("A", "start (Prim)")},
    args=args,
    key={"current edge": draw.EDGE_CURRENT, "reached": draw.NODE_DONE,
         "in the tree": draw.EDGE_PICK},
    readout=readout,
)
