"""What each chapter has to say about itself.

A file in ``algoviz/chapters/`` makes one :class:`Chapter`. The notebook, the home
page's animations and the tests all work from it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import inputs
from .capture import capture_safely
from .structs import Edge, Structure, find_node, graph_from_text


def _subclasses(cls):
    """Every class built on ``cls``, also through another one."""
    for sub in cls.__subclasses__():
        yield sub
        yield from _subclasses(sub)


# What an algorithm can use without importing it.
HELPERS = {"Edge": Edge} | {cls.__name__: cls for cls in _subclasses(Structure)}


def _checked(value, error):
    """``value``, or ValueError if there is an error message."""
    if error:
        raise ValueError(error)
    return value


def number(text, whole=False):
    """The number typed in a box, or ValueError."""
    return _checked(*inputs.parse_number(text, whole=whole))


def start_node(graph, text):
    """The node named in a box, or ValueError."""
    return _checked(*find_node(graph, text))


class _Options(dict):
    """The options by name, with a clear error for a name that is not one."""

    def __missing__(self, name):
        raise LookupError(f"no option called {name!r}, only {', '.join(self) or 'none'}")


@dataclass(frozen=True)
class Box:
    """A one-line box. Read it with :func:`number` or :func:`start_node`."""

    first: str
    label: str


@dataclass(frozen=True)
class Slider:
    """A slider for a whole number."""

    low: int
    high: int
    first: int
    label: str = "n"

    def __post_init__(self):
        if not (self.low < self.high and self.low <= self.first <= self.high):
            raise ValueError(f"the slider {self.label!r} cannot go from {self.low} to "
                             f"{self.high} and start at {self.first}")


@dataclass(frozen=True)
class Values:
    """An input box for a list of numbers."""

    size: Slider
    first: str = "random"
    label: str = "values"
    # Values are drawn from 1 to `top`, or to the size of the list.
    top: int | None = None
    longest: int = inputs.MAX_LEN

    kinds = inputs.ARRAY_PATTERNS
    kind_label, lines = "input", 1

    def example(self, kind, n):
        return inputs.format_array(inputs.make_array(kind, n, self.top))

    def read(self, text, kind):
        return _checked(*inputs.parse_array(text, max_len=self.longest))


@dataclass(frozen=True)
class Graphs:
    """An input box for a graph."""

    size: Slider
    first: str = "sparse"
    label: str = "adjacency list"

    kinds = inputs.GRAPH_SHAPES
    kind_label, lines = "shape", 9

    def example(self, kind, n):
        return inputs.format_adjacency(*inputs.make_graph(kind, n))

    def read(self, text, kind):
        graph, _, error = graph_from_text(text, directed=inputs.is_directed(kind))
        return _checked(graph, error)


@dataclass(frozen=True)
class Card:
    """The input of an animation on the home page.

    It is smaller than the page's own, because the animation is a thumbnail.
    """

    size: int = 7
    kind: str | None = None     # the page's first choice, if None
    text: str | None = None     # the input itself, instead of a size and kind
    options: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Chapter:
    """Everything that differs from one chapter to the next."""

    algorithms: dict            # name in the menu -> module in pseudocode/
    figure: str | dict          # a key of draw.RENDERERS, or one for each name
    source: Values | Graphs     # the input box
    # (name, data, options) -> the algorithm's arguments. Raises ValueError with
    # a message for the reader if it cannot run on them.
    args: Callable
    options: dict = field(default_factory=dict)  # name -> Slider or Box
    key: dict = field(default_factory=dict)      # meaning -> colour in the figure
    readout: Callable | None = None     # frame -> what to show below the figure
    warn: Callable | None = None        # (name, frames, args) -> a warning or None
    highlight: Callable | None = None   # args -> the values to mark in a tree
    card: Card = Card()
    cards: dict = field(default_factory=dict)    # name -> Card, for exceptions
    entry: str = "run"                  # the function to call

    def __post_init__(self):
        """Raise an error that lists the choices for any name that is not one."""
        from .draw import RENDERERS

        def known(what, names, choices):
            for name in names:
                if name not in choices:
                    raise ValueError(f"{what} {name!r} is not one of: "
                                     f"{', '.join(map(repr, choices)) or 'none'}")

        if isinstance(self.figure, dict):
            known("algorithm", self.algorithms, self.figure)
        known("figure", map(self.figure_for, self.algorithms), RENDERERS)
        known("the card for", self.cards, self.algorithms)
        known("kind of input", [self.source.first], self.source.kinds)
        for card in (self.card, *self.cards.values()):
            known("a card's option", card.options, self.options)
            known("a card's kind", [card.kind] if card.kind else [], self.source.kinds)
        for name, module in self.algorithms.items():
            if not hasattr(module, self.entry):
                raise ValueError(f"{name!r} has no function called `{self.entry}` "
                                 f"in {module.__file__}")

    @property
    def sources(self):
        """Name in the menu -> the algorithm's text.

        The files are imported rather than read by path so that marimo's export
        finds them and ships them to the browser.
        """
        return {name: Path(module.__file__).read_text()
                for name, module in self.algorithms.items()}

    def figure_for(self, name):
        return self.figure if isinstance(self.figure, str) else self.figure[name]

    def run(self, name, code, text, kind, options):
        """Run ``code`` on what is in the boxes: ``(run, render)``.

        ``render`` draws one of the run's frames.
        """
        from . import draw

        def make_args():
            args = self.args(name, self.source.read(text, kind), _Options(options))
            if not isinstance(args, tuple):
                raise TypeError("`args` has to return a tuple, not "
                                f"`{type(args).__name__}`. For one value: `(value,)`")
            return args

        args, error = (), None
        try:
            args = make_args()
        except ValueError as exc:
            error = str(exc)
        run = capture_safely(
            code, entry=self.entry, args=args, precondition=error,
            env=HELPERS,
            # The run may have changed its arguments, so the warning gets new ones.
            diagnose=self.warn and (
                lambda frames, _: self.warn(name, frames, make_args())))
        figure = self.figure_for(name)
        run = draw.check(run, figure)
        marked = self.highlight(args) if self.highlight and args else ()
        return run, draw.renderer(figure, run.frames, marked)

    def run_card(self, name):
        """The same, for the algorithm's animation on the home page."""
        card = self.cards.get(name, self.card)
        kind = card.kind or self.source.first
        return self.run(
            name, self.sources[name],
            card.text or self.source.example(kind, card.size), kind,
            {key: spec.first for key, spec in self.options.items()} | card.options)
