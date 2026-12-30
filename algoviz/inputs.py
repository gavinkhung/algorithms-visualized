"""Sample inputs and parsing for the input fields.

Inputs are seeded, so the same pattern and size always give the same input
and step counts can be compared across algorithms.
"""

from __future__ import annotations

import math
import random

ARRAY_PATTERNS = ["random", "sorted", "reversed", "duplicates"]

# Longest array accepted from the text field.
MAX_LEN = 64
# Most values a tree can show with readable labels.
MAX_TREE_KEYS = 32


def make_array(pattern, n, top=None, seed=0):
    """``n`` values in the given pattern: 1..n, or spread over 1..top."""
    if pattern == "duplicates":
        return [(i % 3) + 1 for i in range(n)]
    values = list(range(1, (top or n) + 1))
    random.Random(seed).shuffle(values)
    values = values[:n]
    if pattern in ("sorted", "reversed"):
        values.sort(reverse=pattern == "reversed")
    return values


def format_array(values):
    """Format an array as :func:`parse_array` reads it."""
    return ", ".join(str(v) for v in values)


def parse_array(text, max_len=MAX_LEN):
    """Parse ``5, 2, 9``, ``5 2 9`` or ``[5, 2, 9]``.

    Returns ``(values, error)``; exactly one is None.
    """
    cleaned = text.strip()
    for opener, closer in ("[]", "()"):
        if cleaned.startswith(opener) and cleaned.endswith(closer):
            cleaned = cleaned[1:-1]
            break
    cleaned = cleaned.replace(",", " ").strip()

    if not cleaned:
        return None, "Array is empty. Type some numbers, e.g. `5, 2, 9, 1, 7`."

    values = []
    for token in cleaned.split():
        try:
            values.append(int(token))
        except ValueError:
            try:
                value = float(token)
            except ValueError:
                return None, f"`{token}` is not a number."
            if not math.isfinite(value):
                return None, f"`{token}` is not a finite number."
            values.append(value)

    if len(values) > max_len:
        return None, f"{len(values)} elements is too many (limit {max_len})."
    return values, None


def parse_number(text, label="v", whole=False):
    """One number as ``(number, None)``, or ``(None, message)``.

    Read like an array's values, so a search can match any of them.
    """
    values, _ = parse_array(text)
    if values is None or len(values) != 1:
        return None, f"Type one number for `{label}`."
    value = values[0]
    if not whole:
        return value, None
    if value != int(value):
        return None, f"`{label}` must be a whole number, not {value}."
    return int(value), None


# --------------------------------------------------------------------------
# graphs
# --------------------------------------------------------------------------

GRAPH_SHAPES = ["sparse", "dense", "tree (nested)", "dag", "dag (negative)", "directed",
                "grid"]

MAX_NODES = 26
_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def is_directed(shape):
    return shape.startswith(("dag", "directed"))


def make_graph(shape, n=7, seed=0, max_weight=9):
    """Generate ``(nodes, edges, directed)`` with seeded random weights.

    Undirected shapes start from a spanning tree, so they are connected. DAG
    edges always go from a lower to a higher index, so there are no cycles.
    "directed" can have them.
    "dag (negative)" always includes A->C(1), C->D(1), A->B(3), B->C(-4),
    which Dijkstra gets wrong.
    """
    n = max(2, min(int(n), MAX_NODES))
    rng = random.Random(f"{shape}|{n}|{seed}")
    nodes = list(_LETTERS[:n])
    seen = set()
    edges = []

    def add(a, b, weight):
        if a == b:
            return False
        key = (a, b) if is_directed(shape) else frozenset((a, b))
        if key in seen:
            return False
        seen.add(key)
        edges.append((a, b, weight))
        return True

    if shape == "grid":
        cols = max(2, int(round(n ** 0.5)))
        for i in range(n):
            r, c = divmod(i, cols)
            if c + 1 < cols and i + 1 < n:
                add(nodes[i], nodes[i + 1], rng.randint(1, max_weight))
            if i + cols < n:
                add(nodes[i], nodes[i + cols], rng.randint(1, max_weight))
        return nodes, edges, False

    if shape.startswith("dag"):
        low = -4 if "negative" in shape else 1
        if "negative" in shape and n >= 4:
            a, b, c, d = nodes[:4]
            for u, v, w in ((a, c, 1), (a, b, 3), (b, c, -4), (c, d, 1)):
                add(u, v, w)
        for i in range(1, n):
            add(nodes[rng.randrange(i)], nodes[i], rng.randint(low, max_weight))
        for _ in range(int(0.5 * n)):
            a, b = sorted(rng.sample(range(n), 2))
            add(nodes[a], nodes[b], rng.randint(low, max_weight))
        return nodes, edges, True

    if shape == "directed":
        # A path with a few more edges, which go either way, so most have a cycle.
        for a, b in zip(nodes, nodes[1:]):
            add(a, b, rng.randint(1, max_weight))
        while len(edges) < min(n + n // 3, n * (n - 1) // 2):
            a, b = rng.sample(nodes, 2)
            if (b, a) not in seen:
                add(a, b, rng.randint(1, max_weight))
        return nodes, edges, True

    # Spanning tree first, for connectivity.
    for i in range(1, n):
        add(nodes[rng.randrange(i)], nodes[i], rng.randint(1, max_weight))
    if shape == "tree (nested)":
        return nodes, edges, False

    complete = n * (n - 1) // 2
    extra = max(1, n // 3) if shape == "sparse" else int(0.45 * complete)
    attempts = 0
    while len(edges) < (n - 1) + extra and attempts < 20 * complete:
        attempts += 1
        a, b = rng.sample(range(n), 2)
        add(nodes[a], nodes[b], rng.randint(1, max_weight))
    return nodes, edges, False


def format_adjacency(nodes, edges, directed=False):
    """Format as an adjacency list, one line per node.

    An undirected edge is listed once, under the node that comes first, so
    there is only one place to edit it.
    """
    out = {node: [] for node in nodes}
    for u, v, w in edges:
        if not directed and nodes.index(v) < nodes.index(u):
            u, v = v, u
        out[u].append((v, w))
    lines = []
    for node in nodes:
        listed = ", ".join(f"{v}({w})" for v, w in out.get(node, []))
        lines.append(f"{node}: {listed}")
    return "\n".join(lines)


def _parse_neighbour(item):
    """Parse ``B(4)``, ``B 4`` or ``B`` into ``((name, weight), error)``."""
    if item.endswith(")") and "(" in item:
        head, _, tail = item.partition("(")
        name, raw = head.strip(), tail[:-1].strip()
    else:
        name, *rest = item.split(maxsplit=1)
        raw = rest[0] if rest else None
    if not name:
        return None, "missing neighbour name"
    if "(" in name or ")" in name:
        return None, f"`{item}` has an unmatched bracket"
    if ":" in name or ";" in name or (raw and len(raw.split()) > 1):
        return None, (f"`{item}` is not one neighbour; separate neighbours "
                      "with commas, as in `B(4), C(2)`")
    if raw is None:
        return (name, 1), None
    try:
        weight = int(raw)
    except ValueError:
        try:
            weight = float(raw)
        except ValueError:
            return None, f"`{raw}` is not a weight"
        if not math.isfinite(weight):
            return None, f"`{raw}` is not a finite weight"
    return (name, weight), None


def parse_adjacency(text, directed=False):
    """Parse an adjacency list into ``(nodes, edges, error)``.

    Accepts ``A: B(4), C(2)``, ``A: B 4, C 2`` or ``A: B, C`` (weight 1).
    Blank lines and ``#`` comments are ignored. A repeated edge counts once,
    and must have the same weight.
    """
    nodes = []
    edges = []
    seen = {}

    def note(name):
        if name not in nodes:
            nodes.append(name)

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            return None, None, (
                f"Line {lineno}: expected `NODE: neighbour, ...` "
                f"but found `{line}`."
            )
        head, _, tail = line.partition(":")
        source = head.strip()
        if not source:
            return None, None, f"Line {lineno}: missing a node name."
        note(source)
        for item in tail.split(","):
            item = item.strip()
            if not item:
                continue
            parsed, problem = _parse_neighbour(item)
            if problem:
                return None, None, f"Line {lineno}: {problem}."
            target, weight = parsed
            if target == source:
                return None, None, (
                    f"Line {lineno}: `{source}` links to itself; self-loops "
                    "are not supported."
                )
            note(target)
            key = (source, target) if directed else frozenset((source, target))
            if key in seen:
                if seen[key] != weight:
                    return None, None, (
                        f"Line {lineno}: `{source}`-`{target}` has weight "
                        f"{weight} here but {seen[key]} earlier."
                    )
                continue
            seen[key] = weight
            edges.append((source, target, weight))

    if not nodes:
        return None, None, "No nodes. Try `A: B(3), C(1)` on its own line."
    if len(nodes) > MAX_NODES:
        return None, None, f"{len(nodes)} nodes is too many (limit {MAX_NODES})."
    return nodes, edges, None
