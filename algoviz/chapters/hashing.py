"""Hash tables."""

from algoviz import draw, ui
from algoviz.chapter import Box, Card, Chapter, Slider, Values, number
from pseudocode.hashing import linear_probing, linear_probing_delete, separate_chaining


def args(name, values, options):
    size, distinct = options["buckets"], len(set(values))
    if any(not isinstance(x, int) for x in values):
        raise ValueError("The hash function is `value % buckets`: use integers.")
    # Linear probing needs a slot per distinct value.
    if "Probing" in name and distinct > size:
        raise ValueError(
            f"Linear probing needs at least as many buckets as items: {distinct} "
            f"distinct items into {size} buckets cannot fit.")
    return values, number(options["v"], whole=True), size


def load_factor(frame):
    # A tombstone still takes up its slot.
    table = frame["locals"]["buckets"]
    stored = sum(len(b) if isinstance(b, list) else b is not None for b in table)
    return ui.mo.md(f"**load factor:** `{stored / len(table):.2f}`")


# Values that collide, and room to place them.
PROBING_CARD = Card(text="7, 18, 3, 29, 14, 5", options={"buckets": 11, "v": "18"})

CHAPTER = Chapter(
    algorithms={
        "Separate Chaining": separate_chaining,
        "Linear Probing": linear_probing,
        "Linear Probing + Delete": linear_probing_delete,
    },
    figure="buckets",
    # Spread out, so that some values collide.
    source=Values(Slider(3, 18, 10, "items"), top=99),
    options={"buckets": Slider(2, 24, 11, "buckets"), "v": Box("2", "search v")},
    args=args,
    key={"current": draw.NODE_CURRENT},
    readout=load_factor,
    card=Card(text="5, 2, 6, 3, 1, 4, 8, 7", options={"buckets": 7, "v": "7"}),
    cards={"Linear Probing": PROBING_CARD, "Linear Probing + Delete": PROBING_CARD},
)
