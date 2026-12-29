"""Shared code for the algorithm visualizer notebooks.

``capture``  run a generator-based algorithm, recording locals at each yield
``draw``     matplotlib renderers, one per shape of data
``structs``  Graph, Tree and Node
``ui``       marimo widgets and layout
``inputs``   sample inputs and input parsing
``chapter``  what each chapter has to say about itself
``chapters`` the chapters, one file each
``anim``     frames to GIF

An algorithm is a generator function that mutates its input and yields at
each step to show.
"""

# `draw` (matplotlib), `ui` (marimo) and the chapters are imported explicitly
# by the notebook, so the rest can be imported without them.
from .capture import AlgorithmError, Run, capture, capture_safely, numbers_in
from .inputs import (
    ARRAY_PATTERNS,
    GRAPH_SHAPES,
    MAX_NODES,
    MAX_TREE_KEYS,
    format_adjacency,
    format_array,
    make_array,
    make_graph,
    parse_adjacency,
    parse_array,
    parse_number,
)
from .structs import (
    Edge,
    Graph,
    Node,
    Tree,
    bst_from,
    graph_from_text,
    heap_from,
)

__all__ = [
    "ARRAY_PATTERNS",
    "GRAPH_SHAPES",
    "MAX_NODES",
    "MAX_TREE_KEYS",
    "AlgorithmError",
    "Edge",
    "Graph",
    "Node",
    "Run",
    "Tree",
    "bst_from",
    "capture",
    "capture_safely",
    "format_adjacency",
    "format_array",
    "graph_from_text",
    "heap_from",
    "make_array",
    "make_graph",
    "numbers_in",
    "parse_adjacency",
    "parse_array",
    "parse_number",
]
