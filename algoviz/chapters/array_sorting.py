"""Array sorting."""

from algoviz import draw, ui
from algoviz.chapter import Card, Chapter, Slider, Values
from algoviz.inputs import format_array
from pseudocode.sorting import heap, insertion, merge, quick, selection


def readout(frame):
    live = frame["locals"].get("A")
    return None if live is None else ui.mo.md(f"`A = [{format_array(live)}]`")


CHAPTER = Chapter(
    algorithms={
        "Selection Sort": selection,
        "Insertion Sort": insertion,
        "Merge Sort": merge,
        "Quicksort": quick,
        "Heapsort": heap,
    },
    figure={"Selection Sort": "array", "Insertion Sort": "array", "Merge Sort": "array",
            "Quicksort": "array", "Heapsort": "heap"},
    source=Values(Slider(4, 10, 10), label="array"),
    args=lambda name, values, options: (values,),
    entry="sort",
    key={"current": draw.NODE_CURRENT},
    readout=readout,
    card=Card(10),
    warn=lambda name, frames, args: draw.array_never_changed(frames, args[0]),
)
