"""Tests for the graph, tree, search and hashing presets.

Results are checked against independent references such as networkx,
``sorted`` and Python's own containers.
"""

from __future__ import annotations

import os
import sys

import matplotlib.pyplot as plt
import pytest

import algoviz
import algoviz.draw as draw
from algoviz.chapter import HELPERS
from algoviz.chapters.array_search import CHAPTER as array_presets
from algoviz.chapters.hashing import CHAPTER as hash_presets
from algoviz.chapters.mst import CHAPTER as mst_presets
from algoviz.chapters.shortest_path import CHAPTER as path_presets
from algoviz.chapters.graph_traversal import CHAPTER as walk_presets
from algoviz.chapters.tree_insert import CHAPTER as insert_presets
from algoviz.chapters.tree_search import CHAPTER as search_presets


def check(condition, message):
    assert condition, message


DENSE = "dense"
DAG = "dag"
NEGATIVE = "dag (negative)"


def build_graph(shape=DENSE, n=8):
    nodes, edges, directed = algoviz.make_graph(shape, n)
    return algoviz.Graph(nodes, edges, directed=directed)


def _connected(graph):
    seen, stack = set(), [graph.nodes[0]]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        stack.extend(graph.neighbors(node))
    return seen == set(graph.nodes)


# --------------------------------------------------------------------------
# structs
# --------------------------------------------------------------------------


def test_graph_api():
    """Graph: adjacency, weights, frozen layout."""
    g = build_graph()
    check(g.n_nodes == 8, f"n_nodes={g.n_nodes}")
    check(all(n in g.positions for n in g.nodes), "some node has no position")
    u, v, w = g.edges[0]
    check(g.weight(u, v) == w, f"{u}-{v} weight {g.weight(u, v)} != {w}")
    check(g.weight(v, u) == w, "undirected edge not reachable both ways")
    check(v in g.neighbors(u), f"{u} should neighbour {v}")

    # Graph: layout and generation are deterministic
    again = build_graph()
    check(g.positions == again.positions, "layout is not deterministic")
    check(g.edges == again.edges, "edge generation is not deterministic")

    # Graph: remove_edge and copy are independent
    c = g.copy()
    c.remove_edge(u, v)
    check(c.weight(u, v) is None, "remove_edge left the edge in place")
    check(g.weight(u, v) == w, "copy() aliased the original")


def test_generated_shapes():
    """Make_graph: undirected shapes are always connected."""
    for shape in ("sparse", "dense", "tree (nested)", "grid"):
        for n in (3, 8, 15, 26):
            g = build_graph(shape, n)
            check(g.n_nodes == n, f"{shape}/{n}: got {g.n_nodes} nodes")
            check(_connected(g), f"{shape}/{n} is disconnected")

    # make_graph: density ordering is sparse < dense
    for n in (10, 18):
        sparse = len(build_graph("sparse", n).edges)
        dense = len(build_graph("dense", n).edges)
        tree = len(build_graph("tree (nested)", n).edges)
        check(tree == n - 1, f"tree/{n} has {tree} edges, want {n - 1}")
        check(tree <= sparse < dense, f"n={n}: tree={tree} sparse={sparse} dense={dense}")

    # make_graph: weights are in range
    for shape in algoviz.GRAPH_SHAPES:
        low = -4 if "negative" in shape else 1
        for _, _, w in build_graph(shape, 12).edges:
            check(low <= w <= 9, f"{shape}: weight {w} out of range")


def test_dag_shapes_are_acyclic():
    """make_graph: dag shapes are acyclic."""
    for shape in (DAG, NEGATIVE):
        for n in (4, 10, 20):
            g = build_graph(shape, n)
            check(g.directed, f"{shape} should be directed")
            rank = {node: i for i, node in enumerate(g.nodes)}
            for e in g.edges:
                check(rank[e.src] < rank[e.dst],
                      f"{shape}/{n}: {e.src}->{e.dst} goes backwards")


def test_node_and_tree():
    """Node: binary sugar and 2-3 form snapshot alike."""
    n = algoviz.Node(5)
    n.left = algoviz.Node(3)
    n.right = algoviz.Node(8)
    check(n.value == 5 and n.left.value == 3, "binary accessors broken")
    snap = n.snapshot()
    check(snap.keys == [5], f"keys={snap.keys}")
    check(len(snap.children) == 2, "expected two children")

    three = algoviz.Node(keys=[2, 6], children=[None, None, None])
    check(three.snapshot().keys == [2, 6], "2-3 node keys lost")

    # Tree: bst_from builds a valid search tree
    tree = algoviz.bst_from([5, 3, 8, 1, 4])
    check(tree.root.value == 5, "root should be the first inserted value")
    check(tree.root.left.value == 3, "3 should sit left of 5")

    # heap_from produces a real max-heap
    heap = algoviz.heap_from([3, 9, 1, 14, 8, 7])
    for i in range(len(heap)):
        for c in (2 * i + 1, 2 * i + 2):
            if c < len(heap):
                check(heap[i] >= heap[c],
                      f"heap property broken at {i}/{c}: {heap}")


# --------------------------------------------------------------------------
# graph presets, checked against networkx where possible
# --------------------------------------------------------------------------


def test_adjacency_round_trip():
    """Adjacency list: format -> parse recovers the graph."""
    for shape in algoviz.GRAPH_SHAPES:
        for n in (3, 9, 16):
            nodes, edges, directed = algoviz.make_graph(shape, n)
            text = algoviz.format_adjacency(nodes, edges, directed)
            back_nodes, back_edges, error = algoviz.parse_adjacency(
                text, directed=directed
            )
            check(error is None, f"{shape}/{n}: {error}")
            if error:
                continue
            check(set(back_nodes) == set(nodes),
                  f"{shape}/{n}: nodes {sorted(back_nodes)} != {sorted(nodes)}")
            want = {(u, v) if directed else frozenset((u, v)): w
                    for u, v, w in edges}
            got = {(u, v) if directed else frozenset((u, v)): w
                   for u, v, w in back_edges}
            check(got == want,
                  f"{shape}/{n}: {len(got)} edges parsed, want {len(want)}")


def test_adjacency_parsing_forms_and_errors():
    """Adjacency list: accepts the forms people type."""
    good = {
        "A: B(4), C(2)\nB: A(4)\nC: A(2)": 2,
        "A: B 4, C 2\nB:\nC:": 2,
        "A: B, C": 2,
        "# a comment\n\nA: B(1)\n": 1,
    }
    for text, edge_count in good.items():
        nodes, edges, error = algoviz.parse_adjacency(text)
        check(error is None, f"{text!r} rejected: {error}")
        check(edges is not None and len(edges) == edge_count,
              f"{text!r} -> {edges}")

    # adjacency list: weightless neighbours default to 1
    _, edges, _ = algoviz.parse_adjacency("A: B")
    check(edges == [("A", "B", 1)], f"got {edges}")

    # adjacency list: rejects bad input with a usable message
    bad = ["", "A B C", "A: B(x)", ": B", "A: A"]
    for text in bad:
        nodes, edges, error = algoviz.parse_adjacency(text)
        check(error is not None, f"{text!r} should have been rejected")


def _run_graph(module, name, shape=DENSE, start="A", n=8):
    g = build_graph(shape, n)
    frames, truncated, warning, error = algoviz.capture_safely(
        module.sources[name],
        entry=module.entry,
        args=(g.copy(), start),
        env={"Graph": algoviz.Graph, "Edge": algoviz.Edge},
    )
    check(error is None, f"{name} on {shape}: {error}")
    check(bool(frames), f"{name} on {shape}: no frames")
    return frames


def test_graph_presets_run():
    """Graph presets: all run on every shape they suit."""
    undirected = ["sparse", DENSE, "tree (nested)", "grid"]
    for name in walk_presets.sources:
        shapes = [DAG, NEGATIVE] if name == "Topological Sort" else undirected + [DAG]
        for shape in shapes:
            _run_graph(walk_presets, name, shape)
    for name in path_presets.sources:
        shapes = [NEGATIVE, DENSE] if name == "Bellman-Ford" else undirected
        for shape in shapes:
            _run_graph(path_presets, name, shape)
    for name in mst_presets.sources:
        for shape in undirected:
            _run_graph(mst_presets, name, shape)


def test_traversal_orderings():
    """Dfs / bfs: ordering is a permutation of the reachable nodes."""
    for name in ("DFS", "BFS"):
        for shape in ("sparse", DENSE, "grid"):
            g = build_graph(shape)
            frames = _run_graph(walk_presets, name, shape)
            order = frames[-1]["locals"].get("ordering") or []
            check(sorted(order) == sorted(g.nodes),
                  f"{name}/{shape}: ordering {order}")
            check(len(order) == len(set(order)),
                  f"{name}/{shape}: repeated node in {order}")

    # bfs is breadth-first: depths never decrease
    g = build_graph("grid", 9)
    frames = _run_graph(walk_presets, "BFS", "grid", n=9)
    order = frames[-1]["locals"].get("ordering") or []
    depth = {order[0]: 0}
    for node in order[1:]:
        parents = [p for p in g.neighbors(node) if p in depth]
        depth[node] = min(depth[p] for p in parents) + 1
    seen = [depth[n] for n in order]
    check(seen == sorted(seen), f"bfs visited out of depth order: {seen}")

    # dfs is not breadth-first (it should differ from bfs somewhere)
    dfs = _run_graph(walk_presets, "DFS", DENSE)[-1]["locals"].get("ordering")
    bfs = _run_graph(walk_presets, "BFS", DENSE)[-1]["locals"].get("ordering")
    check(dfs != bfs, "dfs and bfs produced identical orderings")


def test_cycle_check():
    """Cycle check: acyclic on a dag, cyclic on a graph with a cycle."""
    frames = _run_graph(walk_presets, "Cycle Check", DAG)
    check(frames[-1]["label"] == "acyclic",
          f"dag reported {frames[-1]['label']!r}")

    cyclic = algoviz.Graph(["A", "B", "C"],
                           [("A", "B", 1), ("B", "C", 1), ("C", "A", 1)],
                           directed=True)
    frames, _, _, error = algoviz.capture_safely(
        walk_presets.sources["Cycle Check"],
        entry=walk_presets.entry,
        args=(cyclic, "A"),
        env={"Graph": algoviz.Graph, "Edge": algoviz.Edge},
    )
    check(error is None, f"cycle check: {error}")
    if frames:
        check(frames[-1]["label"] == "cycle found",
              f"cyclic graph reported {frames[-1]['label']!r}")


def test_dijkstra_matches_networkx():
    """Dijkstra: distances match networkx."""
    nx = pytest.importorskip("networkx")
    g = build_graph()
    frames = _run_graph(path_presets, "Dijkstra")
    final = frames[-1]["locals"].get("dist")
    check(isinstance(final, dict), "no dist map in the final frame")
    if not isinstance(final, dict):
        return
    ref = nx.Graph()
    for e in g.edges:
        ref.add_edge(e.src, e.dst, weight=e.weight)
    expected = nx.single_source_dijkstra_path_length(ref, "A")
    for node, want in expected.items():
        check(final.get(node) == want,
              f"dist[{node}]={final.get(node)}, networkx says {want}")


def test_mst_presets_match_networkx():
    """Prim and kruskal: MST weight matches networkx."""
    nx = pytest.importorskip("networkx")
    g = build_graph()
    ref = nx.Graph()
    for e in g.edges:
        ref.add_edge(e.src, e.dst, weight=e.weight)
    want = sum(d["weight"] for _, _, d in nx.minimum_spanning_edges(ref, data=True))

    for name in ("Prim", "Kruskal"):
        frames = _run_graph(mst_presets, name)
        chosen = frames[-1]["locals"].get("MST_edges") or []
        check(len(chosen) == g.n_nodes - 1,
              f"{name}: picked {len(chosen)} edges, want {g.n_nodes - 1}")
        total = sum(e[2] for e in chosen)
        check(total == want, f"{name}: MST weight {total}, networkx says {want}")

    # mst: the tree is built incrementally, never shrinking
    for name in ("Prim", "Kruskal"):
        counts = [len(f["locals"].get("MST_edges") or [])
                  for f in _run_graph(mst_presets, name)]
        check(counts == sorted(counts), f"{name}: MST_edges shrank: {counts}")
        check(counts[0] == 0, f"{name}: first frame already had edges")

    # maximum spanning tree is heavier than the minimum
    frames = _run_graph(mst_presets, "Worst-Case Spanning Tree")
    heaviest = sum(e[2] for e in frames[-1]["locals"].get("MST_edges") or [])
    check(heaviest >= want, f"max tree {heaviest} < min tree {want}")


def test_toposort_is_a_valid_order():
    """Toposort: output respects every edge."""
    for n in (5, 12):
        g = build_graph(DAG, n)
        frames = _run_graph(walk_presets, "Topological Sort", DAG, n=n)
        order = frames[-1]["locals"].get("ordering") or []
        check(len(order) == g.n_nodes,
              f"n={n}: ordering has {len(order)} of {g.n_nodes}")
        rank = {node: i for i, node in enumerate(order)}
        for e in g.edges:
            check(rank.get(e.src, -1) < rank.get(e.dst, 10 ** 6),
                  f"n={n}: {e.src}->{e.dst} violates the ordering {order}")


def test_bellman_ford_handles_negative_edges():
    """Bellman-ford: matches networkx on a DAG with negative weights."""
    nx = pytest.importorskip("networkx")
    g = build_graph(NEGATIVE, 9)
    frames = _run_graph(path_presets, "Bellman-Ford", NEGATIVE, n=9)
    dist = frames[-1]["locals"].get("dist") or {}
    ref = nx.DiGraph()
    ref.add_nodes_from(g.nodes)
    for e in g.edges:
        ref.add_edge(e.src, e.dst, weight=e.weight)
    expected = nx.single_source_bellman_ford_path_length(ref, "A")
    for node in g.nodes:
        want = expected.get(node, float("inf"))
        check(dist.get(node) == want,
              f"dist[{node}]={dist.get(node)}, networkx says {want}")


def test_bfs_matches_dijkstra_when_unweighted():
    """Bfs (unweighted): same distances as dijkstra with all weights 1."""
    nodes, edges, _ = algoviz.make_graph("sparse", 10)
    flat = algoviz.Graph(nodes, [(u, v, 1) for u, v, _w in edges])

    def distances(name):
        frames, _, _, error = algoviz.capture_safely(
            path_presets.sources[name],
            entry=path_presets.entry,
            args=(flat.copy(), "A"),
            env={"Graph": algoviz.Graph, "Edge": algoviz.Edge},
        )
        check(error is None, f"{name}: {error}")
        return (frames[-1]["locals"].get("dist") or {}) if frames else {}

    check(distances("BFS (Unweighted)") == distances("Dijkstra"),
          "bfs and dijkstra disagree on an unweighted graph")


# --------------------------------------------------------------------------
# searching presets
# --------------------------------------------------------------------------


def _run_array_search(name, values, target):
    frames, truncated, warning, error = algoviz.capture_safely(
        array_presets.sources[name],
        entry=array_presets.entry,
        args=(list(values), target),
    )
    check(error is None, f"{name}: {error}")
    check(bool(frames), f"{name}: no frames")
    return frames


def test_binary_and_linear_search():
    """Binary / linear search: find present values, reject absent ones."""
    values = list(range(1, 21))
    for name in ("Binary Search", "Linear Scan"):
        for target in (1, 7, 20):
            frames = _run_array_search(name, values, target)
            check("found" in (frames[-1]["label"] or ""),
                  f"{name} target {target}: {frames[-1]['label']!r}")
        frames = _run_array_search(name, values, 99)
        check(frames[-1]["label"] == "not found",
              f"{name} absent: {frames[-1]['label']!r}")

    # binary search takes far fewer steps than a linear scan
    values = list(range(1, 65))
    binary = len(_run_array_search("Binary Search", values, 64))
    linear = len(_run_array_search("Linear Scan", values, 64))
    check(binary * 4 < linear, f"binary={binary} linear={linear}")


def test_quickselect_matches_sorted():
    """Quickselect: k-th smallest agrees with sorted()."""
    values = algoviz.make_array("random", 15)
    for k in (0, 7, 14):
        frames = _run_array_search("Quickselect", values, k)
        label = frames[-1]["label"] or ""
        want = sorted(values)[k]
        check(label == f"answer {want}", f"k={k} gave {label!r}, want {want}")


def _run_hash(name, values, target, nbuckets):
    frames, truncated, warning, error = algoviz.capture_safely(
        hash_presets.sources[name],
        entry=hash_presets.entry,
        args=(list(values), target, nbuckets),
    )
    check(error is None, f"{name}: {error}")
    check(bool(frames), f"{name}: no frames")
    return frames


def test_hash_presets():
    """Hash tables: both strategies find and miss correctly."""
    values = [3, 10, 17, 5, 12, 8]
    for name in ("Separate Chaining", "Linear Probing"):
        frames = _run_hash(name, values, 17, 7 if "Chaining" in name else 13)
        check("found" in (frames[-1]["label"] or ""),
              f"{name}: present value gave {frames[-1]['label']!r}")
        frames = _run_hash(name, values, 99, 7 if "Chaining" in name else 13)
        check(frames[-1]["label"] == "not found",
              f"{name}: absent value gave {frames[-1]['label']!r}")
        buckets = frames[-1]["locals"].get("buckets")
        check(isinstance(buckets, list), f"{name}: no buckets in frame")

    # hash tables: every inserted value is findable
    for name, nb in (("Separate Chaining", 7), ("Linear Probing", 13)):
        for target in values:
            frames = _run_hash(name, values, target, nb)
            check("found" in (frames[-1]["label"] or ""),
                  f"{name}: lost {target}")

    # tombstones: a deleted value stops being found, later ones survive
    frames = _run_hash("Linear Probing + Delete", values, 17, 13)
    check(frames[-1]["label"] == "correctly not found",
          f"tombstone preset ended on {frames[-1]['label']!r}")


def test_chaining_holds_every_value():
    """Separate chaining: no value is dropped, whatever the load factor."""
    values = list(range(1, 16))
    for nbuckets in (2, 5, 16):
        frames = _run_hash("Separate Chaining", values, 1, nbuckets)
        buckets = frames[-1]["locals"].get("buckets") or []
        stored = sorted(v for chain in buckets for v in chain)
        check(stored == sorted(values),
              f"{nbuckets} buckets held {stored}")


# --------------------------------------------------------------------------
# tree presets
# --------------------------------------------------------------------------


def _collect_keys(node):
    if node is None:
        return []
    out = []
    kids = node.children
    left = kids[0] if kids else None
    out += _collect_keys(left)
    for i, key in enumerate(node.keys):
        out.append(key)
        child = kids[i + 1] if len(kids) > i + 1 else None
        out += _collect_keys(child)
    return out


def _run_insert(name, values):
    source = insert_presets.sources[name]
    tree = algoviz.Tree()
    frames, truncated, warning, error = algoviz.capture_safely(
        source,
        entry=insert_presets.entry,
        args=(tree, list(values)),
        env={"Node": algoviz.Node, "Tree": algoviz.Tree},
    )
    check(error is None, f"{name}: {error}")
    return frames, tree


def test_tree_inserts_preserve_order():
    """Bst / avl / 2-3 insert: in-order traversal is sorted."""
    values = [5, 2, 8, 1, 9, 3, 7, 4, 6]
    for name in ("BST Insert", "AVL Insert", "2–3 Insert"):
        frames, tree = _run_insert(name, values)
        if not frames:
            check(False, f"{name}: no frames")
            continue
        keys = _collect_keys(tree.snapshot().root)
        check(keys == sorted(values),
              f"{name}: in-order {keys}, want {sorted(values)}")


def test_avl_stays_balanced():
    """Avl insert: sorted input stays balanced (a plain BST would not)."""
    values = list(range(1, 12))
    frames, tree = _run_insert("AVL Insert", values)

    def depth(node):
        if node is None:
            return 0
        kids = [c for c in node.children if c]
        return 1 + max([depth(c) for c in kids] or [0])

    height = depth(tree.snapshot().root)
    check(height <= 5, f"AVL height {height} for n=11 looks unbalanced")

    _, plain = _run_insert("BST Insert", values)
    check(depth(plain.snapshot().root) == len(values),
          "plain BST on sorted input should degenerate to a chain")


def test_splay_moves_target_to_root():
    """Splay search: the accessed node ends up at the root."""
    values = [5, 2, 8, 1, 9, 3, 7]
    for target in (1, 3, 9, 5):
        tree = algoviz.bst_from(values)
        frames, truncated, warning, error = algoviz.capture_safely(
            search_presets.sources["Splay Search"],
            entry=search_presets.entry,
            args=(tree, target),
            env={"Node": algoviz.Node, "Tree": algoviz.Tree},
        )
        check(error is None, f"splay {target}: {error}")
        if error:
            continue
        check(tree.root.value == target,
              f"splayed {target} but root is {tree.root.value}")
        keys = _collect_keys(tree.snapshot().root)
        check(keys == sorted(values),
              f"splay {target} broke the BST order: {keys}")


def test_bst_search():
    """Bst search: finds present values, rejects absent ones."""
    values = [5, 2, 8, 1, 9, 3, 7]
    for target in values + [99]:
        tree = algoviz.bst_from(values)
        frames, truncated, warning, error = algoviz.capture_safely(
            search_presets.sources["BST Search"],
            entry=search_presets.entry,
            args=(tree, target),
            env={"Node": algoviz.Node, "Tree": algoviz.Tree},
        )
        check(error is None, f"bst search {target}: {error}")
        if not frames:
            continue
        label = frames[-1]["label"] or ""
        want = "found" if target in values else "not found"
        check(want in label, f"bst search {target} ended on {label!r}")


def test_heap_search():
    """Heap search: finds present values, prunes absent ones."""
    heap = algoviz.heap_from([3, 9, 1, 14, 8, 7, 2])
    for target in heap:
        frames, truncated, warning, error = algoviz.capture_safely(
            search_presets.sources["Heap Search"],
            entry=search_presets.entry,
            args=(list(heap), target),
        )
        check(error is None, f"heap search {target}: {error}")
        if frames:
            labels = [f["label"] for f in frames]
            check(any(lbl and "found" in lbl for lbl in labels),
                  f"heap search failed to find {target}")

    frames, _, _, error = algoviz.capture_safely(
        search_presets.sources["Heap Search"],
        entry=search_presets.entry,
        args=(list(heap), 99),
    )
    check(error is None, f"heap search miss: {error}")
    if frames:
        labels = [f["label"] or "" for f in frames]
        check(labels[-1] == "99 not found", f"heap miss ended on {labels[-1]!r}")
        check(not any(lbl.startswith("found") for lbl in labels),
              "heap search claimed to find an absent value")


# --------------------------------------------------------------------------
# renderers
# --------------------------------------------------------------------------


def test_renderers_produce_figures_without_leaking():
    """Graph / tree / bucket renderers draw and close every figure."""
    before = len(plt.get_fignums())

    for module, name, shape in [(path_presets, "Dijkstra", DENSE),
                                (mst_presets, "Prim", "grid"),
                                (walk_presets, "Topological Sort", DAG)]:
        for frame in _run_graph(module, name, shape)[:6]:
            try:
                draw.render_graph(frame)
            except Exception as exc:  # noqa: BLE001
                check(False, f"render_graph on {name}: {type(exc).__name__}: {exc}")
                break

    for name in ("BST Insert", "AVL Insert", "2–3 Insert"):
        frames, _ = _run_insert(name, [5, 2, 8, 1, 9])
        for frame in frames[:6]:
            try:
                draw.render_tree(frame, highlight={5})
            except Exception as exc:  # noqa: BLE001
                check(False, f"render_tree on {name}: {type(exc).__name__}: {exc}")
                break

    for name, nb in (("Separate Chaining", 5), ("Linear Probing", 13)):
        for frame in _run_hash(name, [3, 10, 17, 5], 17, nb)[:8]:
            try:
                draw.render_buckets(frame)
            except Exception as exc:  # noqa: BLE001
                check(False, f"render_buckets on {name}: {type(exc).__name__}: {exc}")
                break

    check(len(plt.get_fignums()) == before,
          f"leaked {len(plt.get_fignums()) - before} figures")


def test_renderer_edge_cases():
    """Renderers survive empty and degenerate input."""
    try:
        draw.render_tree({"locals": {"t": algoviz.Tree().snapshot()},
                          "label": None})
    except Exception as exc:  # noqa: BLE001
        check(False, f"empty tree: {type(exc).__name__}: {exc}")
    try:
        draw.render_buckets({"locals": {"buckets": [None] * 5}, "label": None})
    except Exception as exc:  # noqa: BLE001
        check(False, f"empty buckets: {type(exc).__name__}: {exc}")


# --------------------------------------------------------------------------
# regressions
# --------------------------------------------------------------------------


def test_bellman_ford_on_undirected_graphs():
    """Bellman-ford relaxes undirected edges both ways, from any source."""
    for shape in ("sparse", DENSE, "grid"):
        for start in ("A", "E"):
            frames = _run_graph(path_presets, "Bellman-Ford", shape, start)
            dijkstra = _run_graph(path_presets, "Dijkstra", shape, start)
            got = frames[-1]["locals"]["dist"]
            want = dijkstra[-1]["locals"]["dist"]
            check(got == want, f"{shape} from {start}: {got} != {want}")
            check(all(d != float("inf") for d in got.values()),
                  f"{shape} from {start}: connected graph left a node at inf")


def test_cycle_check_undirected():
    """Cycle check: a tree is acyclic, a triangle is not."""
    for text, want in (("A: B, C\nB: D", "acyclic"),
                       ("A: B\nB: C\nC: A", "cycle found")):
        g, start, error = algoviz.graph_from_text(text, start="A")
        check(error is None, error)
        frames, _, _, error = algoviz.capture_safely(
            walk_presets.sources["Cycle Check"], args=(g, start))
        check(error is None, error)
        check(frames[-1]["label"] == want,
              f"{text!r}: {frames[-1]['label']!r}, expected {want!r}")


def test_start_node_matches_case():
    """graph_from_text: lowercase node names work as the start node."""
    _, start, error = algoviz.graph_from_text("a: b", start="a")
    check(error is None and start == "a", f"lowercase start: {error}")
    _, start, error = algoviz.graph_from_text("A: B", start="a")
    check(error is None and start == "A", f"case-insensitive start: {error}")
    _, _, error = algoviz.graph_from_text("A: B", start="Z")
    check(error is not None, "missing start node not reported")


def test_edge_target_becomes_a_node():
    """Graph: a node seen only as an edge target is still a node."""
    g = algoviz.Graph(["A"], [("A", "Z")])
    check(g.nodes == ["A", "Z"], f"nodes are {g.nodes}")


@pytest.mark.parametrize("source, message", [
    ("x = 1", "define a function named `run`"),
    ("def run(tree, values):\n    tree.root = Node(1)", "Add a bare `yield`"),
])
def test_tree_insert_explains_code_it_cannot_run(source, message):
    """Tree insert: same messages as every other page."""
    run = algoviz.capture_safely(
        source, entry=insert_presets.entry,
        args=(algoviz.Tree(), [3, 1, 2]), env=HELPERS)
    assert message in run.error


def test_quickselect_out_of_range_rank():
    """Quickselect: an out-of-range rank is reported, not an IndexError."""
    for rank in (-1, 4, 7):
        frames, _, _, error = algoviz.capture_safely(
            array_presets.sources["Quickselect"], args=([5, 2, 9, 1], rank))
        check(error is None, f"rank {rank}: {error}")
        check("out of range" in frames[-1]["label"], f"rank {rank}")


def test_probing_delete_reports_full_table():
    """Linear probing + delete: a full table stops cleanly."""
    frames, _, _, error = algoviz.capture_safely(
        hash_presets.sources["Linear Probing + Delete"], args=([1, 2, 3], 1, 2))
    check(error is None, f"full table: {error}")
    check(frames[-1]["label"] == "table is full", frames[-1]["label"])


def test_graph_renderer_tolerates_unhashable_cursor_names():
    """render_graph: a list in a cursor-named local is ignored, not a crash."""
    g = algoviz.Graph(["A", "B"], [("A", "B")])
    fig = draw.render_graph({"locals": {"graph": g.snapshot(), "u": ["A"]},
                             "label": None})
    check(fig is not None, "no figure")


# --------------------------------------------------------------------------
# animation regressions: what each frame shows, not just the final answer
# --------------------------------------------------------------------------




def test_insert_frames_show_the_whole_tree():
    """Tree insert: every frame draws the whole, ordered tree."""
    values = [5, 2, 6, 3, 1, 4, 8, 7, 9, 10]
    for name, src in insert_presets.sources.items():
        frames, _, _, error = algoviz.capture_safely(
            src, entry=insert_presets.entry,
            args=(algoviz.Tree(), list(values)),
            env={"Node": algoviz.Node, "Tree": algoviz.Tree})
        check(error is None, f"{name}: {error}")
        for i, frame in enumerate(frames):
            loc = frame["locals"]
            check("tree" in loc, f"{name} frame {i}: only a subtree in scope")
            keys = _collect_keys(draw._find_tree(loc))
            check(keys == sorted(keys), f"{name} frame {i}: {keys}")
            before = values[:values.index(loc["v"])]
            check(set(before) <= set(keys),
                  f"{name} frame {i} ({frame['label']}): lost "
                  f"{set(before) - set(keys)}")


def test_tree_cursor_is_highlighted():
    """Tree search: the node being visited is drawn in the cursor colour."""
    frames, _, _, error = algoviz.capture_safely(
        search_presets.sources["BST Search"],
        args=(algoviz.bst_from([5, 2, 8, 1, 3]), 3),
        env={"Node": algoviz.Node, "Tree": algoviz.Tree})
    check(error is None, error)
    cursors = [draw._tree_cursor(f["locals"]) for f in frames]
    check(None not in cursors, "a search frame has no cursor")
    check(len(set(cursors)) == 3, f"cursor should visit 5, 2, 3: {cursors}")


def test_heap_sort_boundary_is_drawn():
    """Array renderer: `k` is an ordinary index when there is no scratch row."""
    fig = draw.render_array({"locals": {"A": [3, 1, 2], "k": 2}, "label": None})
    names = {t.get_text() for t in fig.axes[0].texts}
    check("k" in names, "k pointer not drawn without a scratch buffer")


def test_trivial_input_is_a_frame_not_an_error():
    """Sorting one element shows that element instead of an error."""
    from algoviz.chapters.array_sorting import CHAPTER as sort_presets
    for name in ("Merge Sort", "Quicksort", "Heapsort"):
        frames, _, _, error = algoviz.capture_safely(
            sort_presets.sources[name], entry="sort", args=([4],))
        check(error is None, f"{name}: {error}")
        check(frames[-1]["locals"].get("A") == [4], f"{name}: {frames}")


def test_probing_search_stops_after_one_lap():
    """Linear probing + delete: a full table is searched once around, not twice."""
    frames, _, _, error = algoviz.capture_safely(
        hash_presets.sources["Linear Probing + Delete"],
        args=(list(range(7)), 3, 7))
    check(error is None, error)
    walked = [f for f in frames if (f["label"] or "").startswith("walk past")]
    check(len(walked) <= 7, f"walked {len(walked)} slots of 7")


def test_cycle_check_tracks_the_stack():
    """Cycle check: on-stack and finished nodes are kept apart."""
    frames = _run_graph(walk_presets, "Cycle Check", DAG)
    for frame in frames:
        loc = frame["locals"]
        check(not (loc.get("on_stack", set()) & loc.get("done", set())),
              "a node is both on the stack and finished")


_REPLAY = """
import hashlib, sys
sys.path.insert(0, {root!r})
import algoviz
from algoviz import chapters
labels = []
for module in map(chapters.load, ("mst", "shortest_path", "graph_traversal")):
    for name, source in module.sources.items():
        for shape in algoviz.GRAPH_SHAPES:
            nodes, edges, directed = algoviz.make_graph(shape, 9)
            graph = algoviz.Graph(nodes, edges, directed=directed)
            frames, _, _, _ = algoviz.capture_safely(source, args=(graph, "A"))
            labels += [str(f["label"]) for f in frames]
print(hashlib.md5("|".join(labels).encode()).hexdigest())
"""


def test_graph_presets_replay_identically_across_processes():
    """Graph presets: same frames whatever Python's string-hash seed is."""
    import subprocess
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = _REPLAY.format(root=root)
    digests = set()
    for seed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=seed, MPLBACKEND="Agg")
        out = subprocess.run([sys.executable, "-c", script], env=env,
                             capture_output=True, text=True, check=True)
        digests.add(out.stdout.strip())
    check(len(digests) == 1, "frames depend on the hash seed (set ordering)")


def test_floyd_warshall_finds_every_distance():
    """Floyd-Warshall: the table matches networkx, for every pair of nodes."""
    nx = pytest.importorskip("networkx")
    for shape in algoviz.GRAPH_SHAPES:
        g = build_graph(shape)
        table = _run_graph(path_presets, "Floyd-Warshall", shape)[-1]["locals"]["D"]
        ref = nx.DiGraph() if g.directed else nx.Graph()
        ref.add_nodes_from(g.nodes)
        ref.add_weighted_edges_from((e.src, e.dst, e.weight) for e in g.edges)
        expected = nx.floyd_warshall(ref)
        for a, row in zip(g.nodes, table):
            for b, found in zip(g.nodes, row):
                check(found == expected[a][b], f"{shape}: {a} to {b} is {found}")


def test_strongly_connected_components():
    """Tarjan: the components match networkx."""
    nx = pytest.importorskip("networkx")
    for n in range(3, 13):
        g = build_graph("directed", n)
        frames = _run_graph(walk_presets, "Strongly Connected Components", "directed", n=n)
        found = frames[-1]["locals"]["components"]
        ref = nx.DiGraph([(e.src, e.dst) for e in g.edges])
        check(sorted(map(sorted, found))
              == sorted(map(sorted, nx.strongly_connected_components(ref))),
              f"n={n}: {found}")
