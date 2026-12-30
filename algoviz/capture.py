"""Run a generator-based algorithm and record its locals at every ``yield``.

An algorithm is a generator that mutates its input and yields at each step
worth showing. Each frame is a snapshot of the innermost active frame's
locals. No marimo import, so this runs in plain tests.
"""

from __future__ import annotations

import ast
import inspect
import random as _random
import textwrap
from collections import deque
from typing import NamedTuple

from .structs import Node, Structure, Tree, View

MAX_FRAMES = 5000
# Loop turns and calls allowed between yields before a run counts as stuck.
MAX_ITERATIONS = 200_000
# The names an algorithm's source calls the budget and the line notes by.
TICK, LINE = "__tick__", "__line__"
DEFAULT_SEED = 0

_SCALARS = (bool, int, float, str, bytes, type(None))


class AlgorithmError(Exception):
    """A problem with the algorithm's source, worded for its author."""


class AlgorithmFailed(Exception):
    """The algorithm raised partway through; keeps the frames recorded so far."""

    def __init__(self, cause, frames):
        super().__init__(str(cause))
        self.cause = cause
        self.frames = frames


class _Opaque:
    """Marker for values that are not recorded, such as functions."""

    __slots__ = ()

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "<opaque>"


OPAQUE = _Opaque()


def _simple(value) -> bool:
    """True for scalars and tuples of scalars."""
    if isinstance(value, _SCALARS):
        return True
    if isinstance(value, tuple):
        return all(_simple(v) for v in value)
    return False


def snapshot(value):
    """Copy ``value`` so later mutation does not change the recorded frame.

    A :class:`~algoviz.structs.Structure` describes itself. Containers are copied element-wise; anything
    else that is not a scalar becomes :data:`OPAQUE`.
    """
    if isinstance(value, Structure):
        view = value.snapshot()
        if not isinstance(view, View):
            raise TypeError(f"`{type(value).__name__}.snapshot()` has to return a "
                            f"`View`, not `{type(view).__name__}`")
        return view
    if isinstance(value, (list, deque)):
        return [snapshot(v) for v in value]
    if isinstance(value, tuple):
        return tuple(snapshot(v) for v in value)
    if isinstance(value, (set, frozenset)):
        return {v for v in value if _simple(v)}
    if isinstance(value, dict):
        return {k: snapshot(v) for k, v in value.items() if _simple(k)}
    if _simple(value):
        return value
    return OPAQUE


def frame_chain(gen):
    """Frames of a ``yield from`` delegation chain, outermost first."""
    chain = [gen.gi_frame]
    g = gen
    while True:
        nxt = getattr(g, "gi_yieldfrom", None)
        if nxt is None or getattr(nxt, "gi_frame", None) is None:
            break
        g = nxt
        chain.append(g.gi_frame)
    return chain


def record(gen):
    """Snapshot the innermost frame's locals, plus structures from outer frames.

    A recursive helper may only see a subtree, so objects in outer frames
    whose class sets ``in_every_frame`` (Tree, Graph) are added too, unless
    the inner frame already uses the name.
    """
    chain = frame_chain(gen)
    recorded = {}
    for name, value in chain[-1].f_locals.items():
        snap = snapshot(value)
        if snap is not OPAQUE:
            recorded[name] = snap
    for frame in reversed(chain[:-1]):
        for name, value in frame.f_locals.items():
            if (name not in recorded and isinstance(value, Structure)
                    and value.in_every_frame):
                recorded[name] = snapshot(value)
    return recorded


class _Calls:
    """The tree of a run's recursive calls so far.

    Only a call that reaches a ``yield`` is in it.
    """

    def __init__(self):
        self.tree = Tree()
        self.running = []   # (frame, its node), outermost first

    def after(self, chain):
        """``(tree, current node)``, both views, at a step in ``chain``."""
        # A function that mentions its own name is recursive.
        chain = [f for f in chain if f.f_code.co_name in f.f_code.co_names]
        same = 0
        while same < min(len(chain), len(self.running)) \
                and chain[same] is self.running[same][0]:
            same += 1
        del self.running[same:]
        for frame in chain[same:]:
            node = Node(keys=[], children=[])
            if self.running:
                self.running[-1][1].children.append(node)
            else:
                self.tree.root = node
            self.running.append((frame, node))
        for frame, node in self.running:
            node.keys = _works_on(frame.f_locals)
        return self.tree.snapshot(), \
            self.running[-1][1].snapshot() if self.running else None


def _works_on(loc):
    """A call's part of ``A``, or else its first number or name."""
    low = next((loc[k] for k in ("l", "lo") if type(loc.get(k)) is int), None)
    high = next((loc[k] for k in ("h", "hi") if type(loc.get(k)) is int), None)
    if isinstance(loc.get("A"), list) and None not in (low, high):
        return loc["A"][low:high]
    return [v for v in loc.values() if type(v) in (int, float, str)][:1]


def seed_everything(seed=DEFAULT_SEED):
    """Seed ``random`` and numpy so runs and graph layouts are repeatable."""
    if seed is None:
        return
    _random.seed(seed)
    try:
        import numpy as np
    except ImportError:
        return
    np.random.seed(seed)


class _Budget:
    """Raises once a run takes ``MAX_ITERATIONS`` turns without yielding.

    Without it an endless loop would hang the browser tab, where Python cannot
    be interrupted.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.left = MAX_ITERATIONS

    def tick(self):
        self.left -= 1
        if self.left < 0:
            raise TimeoutError(
                f"ran {MAX_ITERATIONS:,} loop iterations or calls without "
                "reaching a `yield`; is this loop endless?"
            )
        return True


class _AddTicks(ast.NodeTransformer):
    """Call the budget at the start of every loop turn and function.

    Every statement also notes its line, just before it runs.

    A ``try`` inside a loop cannot swallow the error for good, because the
    loop's next turn raises it again.
    """

    def _call(self, node, name=TICK, *args):
        call = ast.Call(ast.Name(name, ast.Load()), list(args), [])
        return ast.fix_missing_locations(ast.copy_location(call, node))

    def _note(self, node, at):
        """A statement for the place of ``at`` that notes the line of ``node``."""
        return ast.copy_location(
            ast.Expr(self._call(at, LINE, ast.Constant(node.lineno))), at)

    def generic_visit(self, node):
        super().generic_visit(node)
        for field in ("body", "orelse", "finalbody"):
            block = getattr(node, field, None)
            if isinstance(block, list) and not isinstance(node, (ast.Module, ast.ClassDef)):
                setattr(node, field, [
                    new for old in block for new in (self._note(old, old), old)])
        return node

    def _body(self, node):
        first = node.body[0]
        self.generic_visit(node)
        # A loop's own line runs again at every turn.
        own = [] if isinstance(node, ast.FunctionDef) else [self._note(node, first)]
        node.body[:0] = [ast.copy_location(ast.Expr(self._call(first)), first), *own]
        return node

    visit_For = visit_While = visit_FunctionDef = _body  # noqa: N815

    def visit_comprehension(self, node):
        self.generic_visit(node)
        node.ifs.append(self._call(node.iter))
        return node


def capture(source, entry="run", args=(), env=None, max_frames=MAX_FRAMES,
            seed=DEFAULT_SEED):
    """Execute ``source`` and record one frame per ``yield``.

    ``env`` provides names such as ``Graph`` or ``Tree`` to the source.
    ``seed=None`` leaves the RNGs unseeded.

    Returns ``(frames, truncated)``; each frame is
    ``{"locals": {name: snapshot}, "label": str | None, "calls": (tree, node),
    "line": int, "ran": [int]}``.
    ``line`` is where the run is, and ``ran`` has the lines run since the last step.
    """
    seed_everything(seed)
    budget, ran = _Budget(), set()
    namespace = {**(env or {}), TICK: budget.tick, LINE: ran.add}
    try:
        tree = _AddTicks().visit(ast.parse(textwrap.dedent(source), "<string>"))
        exec(compile(tree, "<string>", "exec"), namespace)  # noqa: S102
    except SyntaxError as exc:
        raise AlgorithmError(
            f"syntax error on line {exc.lineno}: {exc.msg}"
        ) from exc

    if entry not in namespace:
        raise AlgorithmError(f"define a function named `{entry}`")

    gen = namespace[entry](*args)
    if not inspect.isgenerator(gen):
        raise AlgorithmError(
            f"`{entry}` ran to completion instead of yielding, so there is "
            "nothing to animate. Add a bare `yield` at each point you want a "
            "frame, and mutate the input in place rather than returning a copy."
        )

    frames, truncated, calls = [], False, _Calls()
    while True:
        budget.reset()
        try:
            label = next(gen)
            recorded = record(gen)
            tree = calls.after(frame_chain(gen))
        except StopIteration:
            break
        except Exception as exc:  # noqa: BLE001
            raise AlgorithmFailed(exc, frames) from exc
        if len(frames) >= max_frames:
            truncated = True
            break
        frames.append(
            {
                "locals": recorded,
                "label": label if isinstance(label, str) else None,
                "calls": tree,
                "line": frame_chain(gen)[-1].f_lineno,
                "ran": sorted(ran),
            }
        )
        ran.clear()

    if not frames:
        # No yield was reached (e.g. sorting one element): show the arguments.
        try:
            bound = inspect.signature(namespace[entry]).bind(*args).arguments
        except TypeError:
            bound = {}
        frames.append({
            "locals": {k: s for k, s in
                       ((k, snapshot(v)) for k, v in bound.items())
                       if s is not OPAQUE},
            "label": "finished: no steps to show",
            "line": 0, "ran": [],
        })
    return frames, truncated


class Run(NamedTuple):
    """Result of :func:`capture_safely`."""

    frames: list
    truncated: bool
    warning: str | None
    error: str | None


def capture_safely(source, entry="run", args=(), env=None, seed=DEFAULT_SEED,
                   diagnose=None, precondition=None):
    """:func:`capture`, returning errors in a :class:`Run` instead of raising.

    A truthy ``precondition`` is returned as the error without running.
    ``diagnose(frames, args)`` may return a warning string.
    """
    if precondition:
        return Run([], False, None, precondition)
    try:
        frames, truncated = capture(
            source, entry=entry, args=args, env=env, seed=seed
        )
    except AlgorithmError as exc:
        return Run([], False, None, str(exc))
    except AlgorithmFailed as exc:
        return Run(exc.frames, False, None, describe(exc.cause))
    except Exception as exc:  # noqa: BLE001
        return Run([], False, None, describe(exc))
    warning = None
    if diagnose is not None:
        try:
            warning = diagnose(frames, args)
        except Exception:  # noqa: BLE001
            warning = None
    return Run(frames, truncated, warning, None)


def describe(exc):
    """Format as ``"IndexError (line 12): list index out of range"``.

    The line is the deepest one inside the algorithm's source.
    """
    line = None
    tb = exc.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == "<string>":
            line = tb.tb_lineno
        tb = tb.tb_next
    where = f" (line {line})" if line is not None else ""
    return f"{type(exc).__name__}{where}: {exc}"


def numbers_in(frame):
    """Number locals of a frame, excluding bools."""
    return {k: v for k, v in frame["locals"].items() if type(v) in (int, float)}
