"""Array search."""

from algoviz.chapter import Box, Card, Chapter, Slider, Values, number
from pseudocode.array_search import binary_search, linear_scan, quickselect


def warn(name, frames, args):
    if name == "Binary Search" and args[0] != sorted(args[0]):
        return ("Binary search needs a sorted array, so this answer may be wrong. "
                "Pick the `sorted` input.")


CHAPTER = Chapter(
    algorithms={
        "Binary Search": binary_search,
        "Quickselect": quickselect,
        "Linear Scan": linear_scan,
    },
    figure="array",
    source=Values(Slider(4, 14, 12), first="sorted", label="array"),
    # One box for every algorithm, so what is typed survives a change of
    # algorithm. Quickselect takes a rank, not a value to find.
    options={"v": Box("5", "target v (Quickselect: rank, 0 = smallest)")},
    args=lambda name, values, options: (
        values, number(options["v"], whole=name == "Quickselect")),
    warn=warn,
    card=Card(10, options={"v": "7"}),
    cards={"Quickselect": Card(10, "random", options={"v": "0"}),
           "Linear Scan": Card(10, "random", options={"v": "7"})},
)
