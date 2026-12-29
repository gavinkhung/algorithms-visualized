"""Graph traversal."""

from algoviz import draw, ui
from algoviz.chapter import Box, Card, Chapter, Graphs, Slider, start_node
from algoviz.inputs import MAX_NODES
from pseudocode.traversal import bfs, cycle_check, dfs, toposort_kahn


def args(name, graph, options):
    if name == "Topological Sort" and not graph.directed:
        raise ValueError("Topological sort is defined for directed graphs. "
                         "Pick a `dag` shape.")
    # The other algorithms cover every node, wherever they start.
    from_start = name in ("DFS", "BFS")
    return graph, start_node(graph, options["start"]) if from_start else graph.nodes[0]


CHAPTER = Chapter(
    algorithms={
        "DFS": dfs,
        "BFS": bfs,
        "Topological Sort": toposort_kahn,
        "Cycle Check": cycle_check,
    },
    figure="graph",
    source=Graphs(Slider(3, MAX_NODES, 9)),
    options={"start": Box("A", "start")},
    args=args,
    key={"current": draw.NODE_CURRENT, "waiting": draw.NODE_OPEN,
         "visited": draw.NODE_DONE},
    readout=lambda frame: ui.ordered_list(
        frame["locals"].get("ordering"), label="visit order"),
    cards={"Topological Sort": Card(kind="dag"), "Cycle Check": Card(kind="dag")},
)
