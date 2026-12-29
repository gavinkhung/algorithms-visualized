"""Tree insertion."""

from algoviz import draw
from algoviz.chapter import Chapter, Slider, Values
from algoviz.inputs import MAX_TREE_KEYS
from algoviz.structs import Tree
from pseudocode.tree_insert import avl, bst, two_three

CHAPTER = Chapter(
    algorithms={"BST Insert": bst, "AVL Insert": avl, "2–3 Insert": two_three},
    figure="tree",
    source=Values(Slider(3, 12, 8), longest=MAX_TREE_KEYS),
    args=lambda name, values, options: (Tree(), values),
    key={"current": draw.NODE_CURRENT},
)
