"""Tree search."""

from algoviz import draw
from algoviz.chapter import Box, Card, Chapter, Slider, Values, number
from algoviz.inputs import MAX_TREE_KEYS
from algoviz.structs import bst_from, heap_from
from pseudocode.tree_search import bst, heap, splay

CHAPTER = Chapter(
    algorithms={"BST Search": bst, "Splay Search": splay, "Heap Search": heap},
    figure={"BST Search": "tree", "Splay Search": "tree", "Heap Search": "array"},
    source=Values(Slider(3, 20, 9), longest=MAX_TREE_KEYS),
    options={"v": Box("5", "search v")},
    args=lambda name, values, options: (
        heap_from(values) if name == "Heap Search" else bst_from(values),
        number(options["v"])),
    key={"current": draw.NODE_CURRENT, "searched value": draw.NODE_TARGET},
    highlight=lambda args: {args[1]},
    card=Card(options={"v": "1"}),
    cards={"Heap Search": Card()},
)
