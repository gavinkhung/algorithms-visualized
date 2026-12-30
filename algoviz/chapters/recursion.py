"""Recursion."""

from algoviz import draw
from algoviz.chapter import Card, Chapter, Slider, Values
from pseudocode.sorting import merge, quick

CHAPTER = Chapter(
    algorithms={"Merge Sort Calls": merge, "Quicksort Calls": quick},
    figure="calls",
    source=Values(Slider(2, 9, 8), label="array", longest=16),
    args=lambda name, values, options: (values,),
    entry="sort",
    key={"current call": draw.NODE_CURRENT},
    card=Card(8),
)
