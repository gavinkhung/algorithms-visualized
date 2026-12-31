"""Tests for the algoviz core."""

from __future__ import annotations

import random

import matplotlib.pyplot as plt
import pytest
from matplotlib.colors import to_rgba

import algoviz
import algoviz.draw
from algoviz import chapters
from algoviz.chapter import HELPERS, Card, Slider, Values
from algoviz.chapters.array_sorting import CHAPTER as sorting_presets
from utils.validate import EDITOR_WIDTH, algorithm_problems, problems, warnings


def check(condition, message):
    assert condition, message


def run_to_completion(source, array, entry="sort"):
    namespace = {}
    exec(source, namespace)  # noqa: S102
    for _ in namespace[entry](array):
        pass
    return array


def test_presets_sort_correctly():
    """Presets sort correctly, every input pattern."""
    for name, source in sorting_presets.sources.items():
        for pattern in algoviz.ARRAY_PATTERNS:
            sample = algoviz.make_array(pattern, 10)
            result = run_to_completion(source, list(sample))
            check(result == sorted(sample), f"{name}/{pattern} -> {result}")


def test_frame_counts_are_stable():
    # Known frame counts; a change here means the animations changed.
    expected = {"Selection Sort": 55, "Insertion Sort": 35,
                "Merge Sort": 96, "Heapsort": 59}
    for name, want in expected.items():
        frames, _ = algoviz.capture(
            sorting_presets.sources[name],
            entry=sorting_presets.entry,
            args=(algoviz.make_array("random", 10),),
        )
        check(len(frames) == want, f"{name}: {len(frames)} frames, want {want}")


def test_stress():
    """Stress: 300 random inputs per preset, n=0..24, heavy duplicates."""
    rng = random.Random(1234)
    for name, source in sorting_presets.sources.items():
        for _ in range(300):
            n = rng.randrange(0, 25)
            base = [rng.randrange(1, 10) for _ in range(n)]
            result = run_to_completion(source, list(base))
            if result != sorted(base):
                check(False, f"{name} failed on {base}")
                break


def test_quicksort_does_not_degenerate_on_sorted_input():
    # With a random pivot, sorted input is not the worst case.
    def steps(pattern):
        frames, _ = algoviz.capture(
            sorting_presets.sources["Quicksort"],
            entry="sort",
            args=(algoviz.make_array(pattern, 16),),
        )
        return len(frames)

    on_sorted = steps("sorted")
    on_random = steps("random")
    check(
        on_sorted <= 2 * on_random,
        f"sorted={on_sorted} vs random={on_random}: looks like degeneration",
    )


def test_parse_array_accepts_reasonable_input():
    """Array field accepts commas, spaces and brackets."""
    good = {
        "5, 2, 9, 1, 7": [5, 2, 9, 1, 7],
        "5 2 9 1 7": [5, 2, 9, 1, 7],
        "[5, 2, 9]": [5, 2, 9],
        "(5, 2, 9)": [5, 2, 9],
        "  5,2 , 9  ": [5, 2, 9],
        "5,,2": [5, 2],
        "42": [42],
        "3 -1 0 -7": [3, -1, 0, -7],
        "1.5 2.5": [1.5, 2.5],
        "[1, 2, 3]\n": [1, 2, 3],
    }
    for text, want in good.items():
        values, error = algoviz.parse_array(text)
        check(error is None, f"{text!r} rejected: {error}")
        check(values == want, f"{text!r} -> {values}, want {want}")


def test_parse_array_rejects_bad_input():
    """Array field: rejects bad input with a usable message."""
    bad = ["", "   ", "[]", "5, x, 9", "one two", "5; 2", "nan!"]
    for text in bad:
        values, error = algoviz.parse_array(text)
        check(values is None, f"{text!r} should have been rejected")
        check(bool(error), f"{text!r} produced no message")

    values, error = algoviz.parse_array(", ".join("1" * 200))
    check(values is None and "too many" in (error or ""),
          f"oversized input gave {error!r}")


def test_parse_round_trips_with_format():
    """Array field: format -> parse round-trips."""
    for pattern in algoviz.ARRAY_PATTERNS:
        original = algoviz.make_array(pattern, 12)
        values, error = algoviz.parse_array(algoviz.format_array(original))
        check(error is None and values == original,
              f"{pattern} round-trip gave {values!r} ({error})")


def test_renderer_handles_negative_values():
    """Renderer: negative values are drawn, not clipped."""
    fig = algoviz.draw.render_array(
        {"locals": {"A": [3, -5, 0, 7], "i": 1}, "label": None}
    )
    low, high = fig.axes[0].get_ylim()
    check(low < -5, f"y-axis floor {low} clips the -5 bar")
    check(high > 7, f"y-axis top {high} clips the 7 bar")


def test_capture_is_deterministic():
    # Seeded, so quicksort's random pivots replay identically.
    for pattern in ("random", "sorted", "reversed"):
        counts = {
            len(
                algoviz.capture(
                    sorting_presets.sources["Quicksort"],
                    entry="sort",
                    args=(algoviz.make_array(pattern, 16),),
                )[0]
            )
            for _ in range(8)
        }
        check(len(counts) == 1, f"quick/{pattern} varied across runs: {counts}")

    # seed=None still lets it vary
    counts = {
        len(
            algoviz.capture(
                sorting_presets.sources["Quicksort"],
                entry="sort",
                args=(algoviz.make_array("random", 20),),
                seed=None,
            )[0]
        )
        for _ in range(12)
    }
    check(len(counts) > 1, "seed=None should not be deterministic")


def test_rendering_does_not_change_global_settings():
    """Drawing leaves matplotlib's global rcParams alone."""
    before = dict(plt.rcParams)
    algoviz.draw.render_array({"locals": {"A": [3, 1, 2]}, "label": None})
    changed = [k for k in before if plt.rcParams[k] != before[k]]
    check(not changed, f"rcParams leaked globally: {changed[:5]}")


def test_error_messages():
    """Bad input produces an actionable AlgorithmError."""
    cases = {
        "def sort(A):\n    A.sort()\n    return A\n": "ran to completion",
        "def sort(A)\n    yield\n": "syntax error",
        "def mysort(A):\n    yield\n": "define a function named",
    }
    for source, expected in cases.items():
        try:
            algoviz.capture(source, entry="sort", args=([3, 1, 2],))
            check(False, f"expected an error for {source!r}")
        except algoviz.AlgorithmError as exc:
            check(expected in str(exc), f"message was {exc!r}, want {expected!r}")


def test_rebuild_warning_has_no_false_positives():
    # No preset should trigger it, including on already-sorted input.
    for name, source in sorting_presets.sources.items():
        for pattern in algoviz.ARRAY_PATTERNS:
            sample = algoviz.make_array(pattern, 10)
            frames, _ = algoviz.capture(
                source, entry=sorting_presets.entry, args=(list(sample),)
            )
            warning = algoviz.draw.array_never_changed(frames, sample)
            check(warning is None, f"false positive on {name}/{pattern}")


def test_rebuild_warning_still_catches_the_real_mistake():
    """Rebuild warning: still catches building a new list."""
    sample = [5, 2, 9, 1, 7]
    frames, _ = algoviz.capture(
        "def sort(A):\n    B = sorted(A)\n    yield\n",
        entry="sort",
        args=(list(sample),),
    )
    warning = algoviz.draw.array_never_changed(frames, sample)
    check(warning is not None and "`B`" in warning, f"warning was {warning!r}")

    # rebuild warning: other lists do not hide it
    frames, _ = algoviz.capture(
        "def sort(A):\n    B = [None]\n    C = sorted(A)\n    yield\n",
        entry="sort",
        args=(list(sample),),
    )
    warning = algoviz.draw.array_never_changed(frames, sample)
    check(warning is not None and "`C`" in warning, f"warning was {warning!r}")

    # rebuild warning: silent for a read-only algorithm
    frames, _ = algoviz.capture(
        "def sort(A):\n"
        "    lo, hi = 0, len(A)\n"
        "    while lo < hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        yield\n"
        "        if A[mid] < 7: lo = mid + 1\n"
        "        else: hi = mid\n",
        entry="sort",
        args=(list(sample),),
    )
    check(
        algoviz.draw.array_never_changed(frames, sample) is None,
        "binary search should not be flagged",
    )


def test_renderer_does_not_leak_figures():
    """Renderer closes every figure it opens."""
    frames, _ = algoviz.capture(
        sorting_presets.sources["Merge Sort"],
        entry="sort",
        args=(algoviz.make_array("random", 10),),
    )
    before = len(plt.get_fignums())
    for frame in frames[:40]:
        algoviz.draw.render_array(frame)
    check(
        len(plt.get_fignums()) == before,
        f"leaked {len(plt.get_fignums()) - before} figures",
    )


def test_renderer_edge_cases():
    """Renderer survives awkward frames."""
    cases = {
        "empty array": {"locals": {"A": []}, "label": None},
        "index at n": {"locals": {"A": [3, 1, 2], "i": 3}, "label": None},
        "unfilled scratch": {
            "locals": {"A": [4, 1], "T": [None, None], "k": 0}, "label": None
        },
        "non-numeric value": {"locals": {"A": ["zz", 2]}, "label": None},
    }
    for name, frame in cases.items():
        try:
            algoviz.draw.render_array(frame)
        except Exception as exc:  # noqa: BLE001
            check(False, f"{name}: {type(exc).__name__}: {exc}")


def test_snapshot_isolates_history():
    """Snapshots are immune to later mutation."""
    frames, _ = algoviz.capture(
        "def sort(A):\n    yield\n    A[0] = 999\n    yield\n",
        entry="sort",
        args=([1, 2, 3],),
    )
    check(frames[0]["locals"]["A"] == [1, 2, 3], "frame 0 was retroactively edited")
    check(frames[1]["locals"]["A"] == [999, 2, 3], "frame 1 missed the write")


def test_snapshot_handles_graph_shaped_state():
    # Sets of tuples and node-keyed dicts survive capture.
    frames, _ = algoviz.capture(
        "def run():\n"
        "    dist = {'a': 0, 'b': 4}\n"
        "    tree = {('a','b'), ('b','c')}\n"
        "    order = ['a', 'b']\n"
        "    yield\n"
        "    dist['b'] = 3\n"
        "    yield\n",
        entry="run",
    )
    check(frames[0]["locals"]["dist"] == {"a": 0, "b": 4}, "dict not captured")
    check(("a", "b") in frames[0]["locals"]["tree"], "set of tuples not captured")
    check(frames[0]["locals"]["order"] == ["a", "b"], "list not captured")
    check(frames[1]["locals"]["dist"]["b"] == 3, "dict update not captured")
    check(frames[0]["locals"]["dist"]["b"] == 4, "dict snapshot was aliased")


def test_all_negative_array_stays_on_screen():
    """renderer: an all-negative array keeps bars and pointers in view."""
    fig = algoviz.draw.render_array(
        {"locals": {"A": [-3, -1, -2], "i": 0}, "label": None}
    )
    low, high = fig.axes[0].get_ylim()
    check(low < -3, f"y-axis floor {low} clips the -3 bar")
    check(high > 0, f"y-axis top {high} hides the pointer row above 0")


def test_parse_array_rejects_non_finite():
    """parse_array: nan and inf are rejected."""
    for text in ("1, nan", "inf", "-inf 2"):
        values, error = algoviz.parse_array(text)
        check(values is None and error, f"{text!r} accepted: {values}")


def test_truncation_only_when_frames_were_dropped():
    """capture: hitting exactly max_frames is not truncation."""
    src = "def run(n):\n    for _ in range(n):\n        yield\n"
    frames, truncated = algoviz.capture(src, args=(5,), max_frames=5)
    check(len(frames) == 5 and not truncated, "exact fit marked truncated")
    frames, truncated = algoviz.capture(src, args=(6,), max_frames=5)
    check(len(frames) == 5 and truncated, "overflow not marked truncated")


def test_parse_number_reads_a_search_box():
    """parse_number: keeps what was typed, or explains what is wrong."""
    check(algoviz.parse_number("7") == (7, None), "7")
    check(algoviz.parse_number(" 2.5 ") == (2.5, None), "2.5")
    check(algoviz.parse_number("5000") == (5000, None), "5000")
    check(algoviz.parse_number("7.0", whole=True) == (7, None), "7.0")
    for text, whole in (("", False), ("x", False), ("1 2", False),
                        ("nan", False), ("2.5", True)):
        value, error = algoviz.parse_number(text, whole=whole)
        check(value is None and error, f"{text!r} accepted")


def test_crash_keeps_frames_and_names_the_line():
    """A mid-run exception keeps the frames so far and reports the line."""
    src = (
        "def sort(A):\n"          # line 1
        "    for i in range(3):\n"
        "        yield\n"
        "    A[99] = 0\n"          # line 4: IndexError
    )
    frames, _, _, error = algoviz.capture_safely(src, entry="sort", args=([1, 2],))
    check(len(frames) == 3, f"kept {len(frames)} frames, want 3")
    check(error.startswith("IndexError (line 4)"), f"error was {error!r}")


def test_viewport_survives_an_undrawable_frame():
    """A frame the renderer cannot draw becomes a message, not a crash."""
    from algoviz import ui

    frame = {"locals": {"x": 1}, "label": "<b>not bold</b>"}
    run = algoviz.Run([frame], False, None, None)
    out = ui.viewport(run, 0, algoviz.draw.render_array, None, name="x")
    check("Nothing to draw" in out.text, "renderer error not reported")
    ok = {"locals": {"A": [2, 1]}, "label": "A[i] < v"}
    run = algoviz.Run([ok], False, None, None)
    out = ui.viewport(run, 0, algoviz.draw.render_array, None, name="x")
    check("A[i] &lt; v" in out.text, "label not escaped")


def test_downloads_frame_and_animation():
    """Each visual offers its frame as PNG and its run as a GIF."""
    from algoviz import ui
    from algoviz.anim import gif_bytes

    frames, _ = algoviz.capture(
        sorting_presets.sources["Insertion Sort"], entry="sort", args=([3, 1, 2],))
    data, count = gif_bytes(frames, algoviz.draw.render_array)
    check(data[:6] == b"GIF89a" and count == len(frames), "not a GIF of the run")
    out = ui.viewport(algoviz.Run(frames, False, None, None), 1,
                      algoviz.draw.render_array, None, name="insertion")
    for want in ("Download frame (PNG)", "Download animation (GIF)"):
        check(want in out.text, f"missing {want!r}")


def test_an_animation_can_be_centred_on_a_larger_canvas():
    """With a size, a GIF is that big with the figure in its middle, and a smaller size is refused."""
    import io

    from PIL import Image

    from algoviz.anim import gif_bytes, pictures

    frames, _ = algoviz.capture(
        sorting_presets.sources["Insertion Sort"], entry="sort", args=([3, 1, 2],))
    plain = pictures(frames[:1], algoviz.draw.render_array)[0]
    size = (plain.width + 100, plain.height + 200)
    data, _ = gif_bytes(frames, algoviz.draw.render_array, size=size)
    card = Image.open(io.BytesIO(data)).convert("RGB")
    check(card.size == size, f"the GIF is {card.size}, not {size}")
    white = (255, 255, 255)
    for name, box in {"top": (0, 0, size[0], 100), "bottom": (0, size[1] - 100, *size),
                      "left": (0, 0, 50, size[1]), "right": (size[0] - 50, 0, *size)}.items():
        check(card.crop(box).getcolors() == [((box[2] - box[0]) * (box[3] - box[1]), white)],
              f"the {name} margin is not blank")
    check(card.crop((50, 100, size[0] - 50, size[1] - 100)).getcolors(1 << 16) != [(plain.width * plain.height, white)],
          "the figure is not in the middle")
    with pytest.raises(ValueError, match="larger than"):
        gif_bytes(frames, algoviz.draw.render_array, size=(100, 100))


@pytest.mark.parametrize("name", chapters.names())
def test_a_chapter_has_no_problems(name):
    assert problems(name) == []


@pytest.mark.parametrize("name, algorithm, text, kind, options, message", [
    ("array_search", "Quickselect", "3, 1", "random", {"v": "1.5"}, "whole number"),
    ("array_search", "Linear Scan", "3, x", "random", {"v": "1"}, "`x` is not a number"),
    ("hashing", "Linear Probing", "1, 2, 3", "random", {"buckets": 2}, "cannot fit"),
    ("hashing", "Separate Chaining", "1.5", "random", {}, "use integers"),
    ("hashing", "Separate Chaining", "1", "random", {"v": ""}, "Type one number"),
    ("graph_traversal", "DFS", "A: B", "sparse", {"start": "z"}, "`z` is not a node"),
    ("graph_traversal", "BFS", "A: B", "sparse", {"start": " "}, "Type the name"),
    ("graph_traversal", "Topological Sort", "A: B", "sparse", {}, "Pick a `dag` shape"),
    ("mst", "Kruskal", "A: B", "dag", {}, "Pick a shape other than"),
])
def test_input_an_algorithm_cannot_use_is_explained(
        name, algorithm, text, kind, options, message):
    from algoviz import chapters

    chapter = chapters.load(name)
    options = {key: spec.first for key, spec in chapter.options.items()} | options
    run, _ = chapter.run(algorithm, chapter.sources[algorithm], text, kind, options)
    assert run.frames == [] and message in run.error


@pytest.mark.parametrize("name, algorithm, text, kind, message", [
    ("array_search", "Binary Search", "3, 1, 2", "random", "needs a sorted array"),
    ("array_search", "Linear Scan", "3, 1, 2", "random", None),
    ("shortest_path", "Dijkstra", "A: B(-1)", "dag", "non-negative weights"),
    ("shortest_path", "Bellman-Ford", "A: B(-1)", "dag", None),
])
def test_an_answer_that_may_be_wrong_has_a_warning(
        name, algorithm, text, kind, message):
    from algoviz import chapters

    chapter = chapters.load(name)
    options = {key: spec.first for key, spec in chapter.options.items()}
    run, _ = chapter.run(algorithm, chapter.sources[algorithm], text, kind, options)
    assert run.frames and (message in run.warning if message else not run.warning)


@pytest.mark.parametrize("name, algorithm, code, text, kind, options, message", [
    ("shortest_path", "Dijkstra",
     "def run(graph, start):\n    for e in list(graph.edges):\n"
     "        graph.remove_edge(e.src, e.dst)\n        yield\n",
     "A: B(-1)", "dag", {"start": "A"}, "non-negative weights"),
    ("array_search", "Binary Search",
     "def run(A, v):\n    yield\n    A.sort()\n    yield\n",
     "3, 1, 2", "random", {"v": "1"}, "needs a sorted array"),
])
def test_a_warning_is_about_the_input_as_typed(
        name, algorithm, code, text, kind, options, message):
    from algoviz import chapters

    run, _ = chapters.load(name).run(algorithm, code, text, kind, options)
    assert run.error is None and message in run.warning


@pytest.mark.parametrize("frames", [1, 2, 5])
def test_auto_play_stops_and_keeps_its_wrapper(frames):
    from algoviz import ui

    state = {"step": 0, "playing": True}
    for _ in range(20):
        shown = ui.heartbeat(
            state["playing"], None, [0] * frames, lambda: state["step"],
            lambda v: state.update(step=v), lambda v: state.update(playing=v),
        )
        # Output while paused too, or the controls would move.
        assert shown is not None
    assert state == {"step": frames - 1, "playing": False}


@pytest.mark.parametrize("values", [
    [3, 1, 2], list(range(1, 12)), [-999, 872, -640, 731, 999]])
def test_stacked_pointer_names_do_not_overlap(values):
    from algoviz import draw

    for scratch in ({}, {"T": [1, 2]}):
        figure = draw.render_array({"locals": {
            "A": values, "i": 1, "j": 1, "m": 1, **scratch}})
        figure.canvas.draw()
        axes = figure.axes[0]
        boxes = {t.get_text(): t.get_window_extent() for t in axes.texts}
        assert not boxes["i"].overlaps(boxes["j"])
        assert not boxes["j"].overlaps(boxes["m"])
        assert boxes["m"].y1 <= axes.get_window_extent().y1 + 1


@pytest.mark.parametrize("source, frames", [
    ("def sort(A):\n    yield\n    while True:\n        pass", 1),
    ("def sort(A):\n    while True:\n        pass", 0),
    ("while True:\n    pass", 0),
])
def test_endless_loop_is_reported(source, frames):
    run = algoviz.capture_safely(source, entry="sort", args=([1, 2],))
    assert "without reaching a `yield`" in run.error
    assert len(run.frames) == frames


def test_undirected_edge_has_one_place_to_edit():
    nodes, edges, _ = algoviz.make_graph("dense", 8)
    text = algoviz.format_adjacency(nodes, edges)
    assert text.count("(") == len(edges)
    _, parsed, error = algoviz.parse_adjacency(text)
    assert error is None
    assert ({(frozenset(e[:2]), e[2]) for e in parsed}
            == {(frozenset(e[:2]), e[2]) for e in edges})
    assert "earlier" in algoviz.parse_adjacency("A: B(2)\nB: A(9)")[2]


@pytest.mark.parametrize("values", [
    [11, 10, 9, 8, 7, 6, 5, 4], [3, -9, 5, -2, 8, 0, -4, 1],
])
def test_merge_keeps_one_scale(values):
    from algoviz import draw
    from algoviz.chapters.array_sorting import CHAPTER as sorting

    run = algoviz.capture_safely(sorting.sources["Merge Sort"], entry=sorting.entry,
                                 args=(values,), env=HELPERS)
    assert run.error is None
    limits = set()
    for frame in run.frames:
        axes = draw.render_array(frame).axes
        if len(axes) < 2:
            continue
        limits.add(axes[0].get_ylim())
        low, high = axes[1].get_ylim()
        assert all(low <= bar.get_y() + bar.get_height() <= high
                   for bar in axes[1].patches)
    assert len(limits) == 1


def test_two_way_edges_show_both_weights():
    from algoviz import draw

    graph, start, _ = algoviz.graph_from_text(
        "A: B(1)\nB: A(5), C(0.1)", directed=True, start="A")
    run = algoviz.capture_safely(
        "def run(graph, start):\n    dist = {'A': 0, 'B': 0.1 + 0.2}\n    yield",
        entry="run", args=(graph, start))
    texts = draw.render_graph(run.frames[0]).axes[0].texts
    at = {t.get_text(): t.get_position() for t in texts}
    assert at["1"] != at["5"]
    assert "0.3" in at and "0.1" in at


def test_probing_label_names_the_marked_slot():
    from algoviz.chapters.hashing import CHAPTER as hashing

    run = algoviz.capture_safely(
        hashing.sources["Linear Probing + Delete"], entry=hashing.entry,
        args=([10, 3, 17, 24, 5], 3, 7), env=HELPERS)
    walked = [f for f in run.frames if (f["label"] or "").startswith("walk")]
    assert walked
    for frame in walked:
        assert frame["label"].endswith(f" {frame['locals']['b']}")


@pytest.mark.parametrize("source", [
    "def run(A):\n    yield\n    while True:\n        try:\n            x = 1\n"
    "        except:\n            pass",
    "def run(A):\n    yield\n    while True:\n        try:\n"
    "            while True:\n                pass\n        except Exception:\n"
    "            pass",
    "def run(A):\n    yield\n    f(60)\n\ndef f(n):\n    return n and f(n - 1) + f(n - 1)",
    "import itertools\ndef run(A):\n    yield\n    [x for x in itertools.count()]",
])
def test_no_loop_escapes_the_budget(source):
    run = algoviz.capture_safely(source, args=([1, 2],))
    assert "without reaching a `yield`" in run.error
    assert len(run.frames) == 1


def test_a_tree_linked_to_itself_keeps_its_frames():
    source = ("def run(tree):\n    yield\n    yield\n"
              "    tree.root.left.left = tree.root\n    yield")
    run = algoviz.capture_safely(source, args=(algoviz.bst_from([5, 2, 8]),))
    assert "node 5 is linked to one of its own descendants" in run.error
    assert len(run.frames) == 2


@pytest.mark.parametrize("text, directed, message", [
    ("A: B(nan)", False, "finite"),
    ("A: B(inf)", False, "finite"),
    ("A: B(", False, "bracket"),
    ("A: B(9), B(2)", True, "earlier"),
])
def test_bad_edges_are_reported(text, directed, message):
    assert message in algoviz.parse_adjacency(text, directed=directed)[2]


def test_long_numbers_keep_their_digits():
    from algoviz.draw import number_text

    assert number_text(12345678901.5) == "12345678901.5"
    assert number_text(0.1 + 0.2) == "0.3"


def test_huge_whole_numbers_draw():
    """Past the range of a C long, which is 2**31 in the browser."""
    from algoviz import draw

    figure = draw.render_array({"locals": {"A": [10**20, 5, 2]}, "label": None})
    assert str(10**20) in {t.get_text() for t in figure.axes[0].texts}


def test_a_bad_readout_leaves_the_rest_of_the_page():
    from algoviz import ui

    run = algoviz.Run([{"locals": {"A": [2, 1]}, "label": None}], False, None, None)
    out = ui.viewport(run, 0, algoviz.draw.render_array, "CONTROLS", name="x",
                      extra=lambda _f: ui.ordered_list(5, label="settled"))
    for want in ("CONTROLS", "Can't show the values here", "Download frame"):
        assert want in out.text or want.replace("'", "&#x27;") in out.text


@pytest.mark.parametrize("at", [None, 0, 4, 5, 9, 11])
def test_folded_chain_keeps_the_compared_item(at):
    from algoviz import draw

    items = list(range(100, 112))
    cells = draw._fold(items, at)
    assert len(cells) <= draw.CHAIN_LANES
    assert at is None or (str(items[at]), at) in cells
    hidden = sum(int(text[1:]) for text, index in cells if index is None)
    assert hidden + sum(index is not None for _, index in cells) == len(items)


def test_merge_rows_share_one_scale():
    """The same value is the same height in the array and every scratch row."""
    from algoviz import draw

    for scratch in ({"T": [8, 4]}, {"T": [8, 4], "C": [4, 8], "D": [8, 8]}):
        figure = draw.render_array({"locals": {"A": [4, 8], **scratch}, "label": None})
        tall = [max(b.get_window_extent().height for b in axes.patches)
                for axes in figure.axes]
        assert len(tall) == 1 + len(scratch)
        assert max(tall) - min(tall) < 1


def test_every_list_gets_a_row():
    """`A` first, then the other lists in alphabetical order."""
    from algoviz import draw

    source = sorting_presets.sources["Merge Sort"].replace(
        "    T = [None] * (h - l)\n",
        "    T = [None] * (h - l)\n    C = [None] * (h - l)\n")
    frames, _ = algoviz.capture(source, entry="sort", args=([3, 1, 2, 4],))
    figure = draw.render_array(frames[-1])
    assert [axes.get_title(loc="left") for axes in figure.axes] == [
        "", "C  (scratch)", "T  (scratch)"]


@pytest.mark.parametrize("name", ["BST Search", "Splay Search"])
def test_lists_are_drawn_below_a_tree(name):
    """Same rows as under an array; a list of nodes shows their keys."""
    from algoviz import draw
    from algoviz.chapters.tree_search import CHAPTER as tree_search

    source = tree_search.sources[name].replace(
        "    node = tree.root\n",
        "    node = tree.root\n    Z = [4, None]\n    C = [tree.root]\n    k = 0\n", 1)
    frames, _ = algoviz.capture(
        source, entry="run", args=(algoviz.bst_from([5, 3, 8]), 5))
    figure = draw.render_tree(frames[0])
    tree, *rows = figure.axes
    assert [axes.get_title(loc="left") for axes in rows] == [
        "C  (scratch)", "Z  (scratch)"]
    assert [[t.get_text() for t in axes.texts] for axes in rows] == [
        ["5", "k"], ["4", "k"]]
    # The rows are below the tree, which keeps its size.
    figure.canvas.draw()
    assert tree.bbox.y0 > rows[0].bbox.y1 > rows[1].bbox.y1
    alone = draw.render_tree({"locals": {"tree": frames[0]["locals"]["tree"]}})
    assert abs(tree.bbox.height - alone.axes[0].bbox.height) < 1


@pytest.mark.parametrize("values", [
    list(range(20)), list(range(32)), algoviz.make_array("random", 32)])
def test_tree_labels_stay_readable(values):
    from algoviz import draw

    figure = draw.render_tree(
        {"locals": {"tree": algoviz.bst_from(values).snapshot()}, "label": None})
    axes = figure.axes[0]
    assert min(t.get_fontsize() for t in axes.texts) >= 6.5
    # The outer nodes are not cut off.
    radius = axes.collections[0].get_sizes()[0] ** 0.5 / 2 * figure.dpi / 72
    left, right = (axes.transData.transform((x, 0))[0] for x in (0, len(values) - 1))
    assert left - radius >= axes.bbox.x0 and right + radius <= axes.bbox.x1


def test_only_the_direction_used_is_highlighted():
    from algoviz import draw

    graph, _, _ = algoviz.graph_from_text("A: B(1)\nB: A(5)", directed=True)
    figure = draw.render_graph({"locals": {
        "graph": graph.snapshot(), "pred": {"B": "A"}}, "label": None})
    lines = {tuple(c.get_linewidth()): len(c.get_segments())
             for c in figure.axes[0].collections if hasattr(c, "get_segments")}
    assert lines == {(2.4,): 1, (1.0,): 1}


def test_timer_is_not_in_the_switch_cell():
    """marimo does not re-run a switch's own cell when it is flipped, so a
    timer made there never starts and auto-play stops after one step."""
    from pathlib import Path

    notebook = Path(__file__).parent.parent / "notebooks" / "chapter.py"
    cells = notebook.read_text().split("@app.cell")
    assert sum("ui.timer(" in c for c in cells) == 1
    assert not any("ui.timer(" in c and "ui.transport(" in c for c in cells)


def test_tree_height_is_the_same_all_run():
    from algoviz import draw
    from algoviz.chapters.tree_search import CHAPTER as tree_search

    run = algoviz.capture_safely(
        tree_search.sources["Splay Search"], env=HELPERS,
        args=(algoviz.bst_from(range(20, 0, -1)), 5))
    layout = draw.tree_layout(run.frames)
    # The list `path` only exists once the splaying starts.
    assert layout == (20, {"path": draw.LIST_HEIGHT})
    assert len({draw.render_tree(f, layout=layout).get_figheight()
                for f in run.frames}) == 1


@pytest.mark.parametrize("loc, renderer, message", [
    ({"A": [2, 1], "x": 2**20000}, "render_array", "show the values here"),
    ({"graph": algoviz.graph_from_text(r"A: $\foo$")[0].snapshot()},
     "render_graph", "Nothing to draw at step 1"),
])
def test_a_figure_or_number_that_cannot_be_shown(loc, renderer, message):
    """The controls stay when saving the figure or printing a number fails."""
    from algoviz import ui

    run = algoviz.Run([{"locals": loc, "label": None}], False, None, None)
    out = ui.viewport(run, 0, getattr(algoviz.draw, renderer), "CONTROLS", name="x")
    assert "CONTROLS" in out.text and message in out.text


@pytest.mark.parametrize("text", [
    "A: B 4 C 2", "A: B: 3", "A: B;C", "A: B(4) C(2)"])
def test_a_missing_comma_is_reported(text):
    assert "commas" in algoviz.parse_adjacency(text)[2]


@pytest.mark.parametrize("at_bar", [
    {"i": 0, "j": 0, "swaps": 0, "compares": 0},
    {"N": 10, "i": 0, "j": 1, "m": 0, "swaps": 0, "compares": 0},
    {"i": 3, "j": 3, "m": 3, "a": 3, "b": 3},
    {"compares": 2, "swaps": 3, "i": 4, "j": 5, "m": 6, "n": 10},
])
def test_counters_do_not_overlap_other_pointer_names(at_bar):
    from algoviz import draw

    figure = draw.render_array({"locals": {"A": list(range(1, 11)), **at_bar}})
    figure.canvas.draw()
    boxes = [t.get_window_extent() for t in figure.axes[0].texts
             if t.get_text() in at_bar]
    assert len(boxes) == len(at_bar)
    assert not any(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[:i])
    assert max(b.y1 for b in boxes) <= figure.bbox.y1


def test_hashing_page_starts_with_a_collision():
    from algoviz.chapters.hashing import CHAPTER as hashing

    values = algoviz.make_array("random", 10, top=99)
    for name in ("Linear Probing", "Linear Probing + Delete"):
        run = algoviz.capture_safely(hashing.sources[name], args=(values, 2, 11))
        assert any((f["label"] or "").startswith("probe") for f in run.frames)


def test_choosing_an_algorithm_only_resets_the_code():
    """What is typed in the other boxes has to survive a comparison."""
    from pathlib import Path

    notebook = Path(__file__).parent.parent / "notebooks" / "chapter.py"
    for cell in notebook.read_text().split("@app.cell"):
        if "ui.inputs(" in cell or "ui.input_box(" in cell:
            assert "algo.value" not in cell and "options.value" not in cell


def test_both_tree_pages_limit_their_values():
    from algoviz import chapters

    for name in ("tree_search", "tree_insert"):
        assert chapters.load(name).source.longest == algoviz.MAX_TREE_KEYS


def test_pointers_of_an_algorithm_have_different_colours():
    from algoviz import draw
    from algoviz.chapters.array_search import CHAPTER as array_search
    from algoviz.chapters.array_sorting import CHAPTER as sorting

    for module in (sorting, array_search):
        for name, source in module.sources.items():
            args = [[5, 3, 8, 1, 9, 2]] + ([2] if module is array_search else [])
            run = algoviz.capture_safely(source, entry=module.entry, args=args)
            for frame in run.frames:
                names = {k for k, v in frame["locals"].items()
                         if type(v) is int and k not in draw.VALUE_NAMES}
                assert len({draw.color_for(n) for n in names}) == len(names), (
                    f"{name}: {names}")


def test_probing_visits_each_slot_once_and_needs_a_value_to_delete():
    from algoviz.chapters.hashing import CHAPTER as hashing

    def labels(name, values, v):
        run = algoviz.capture_safely(hashing.sources[name], args=(values, v, 5))
        return [f["label"] or "" for f in run.frames]

    seen = labels("Linear Probing", [0, 1, 2, 3, 4], 9)
    assert [s for s in seen if s.startswith("probe")] == [
        "probe 0", "probe 1", "probe 2", "probe 3"]
    seen = labels("Linear Probing + Delete", [0, 1], 9)
    assert seen[-1] == "9 is not in the table: nothing to delete"
    assert not any("again" in s for s in seen)


def test_long_node_names_stay_inside_the_figure():
    from algoviz import draw

    graph, _, _ = algoviz.graph_from_text(
        "San_Francisco: New York City(7), Los Angeles(3)\n"
        "New York City: Los Angeles(9)\nLos Angeles: Ouagadougou-Burkina(2)")
    figure = draw.render_graph({"locals": {
        "graph": graph.snapshot(), "visited": set(graph.nodes)}})
    figure.canvas.draw()
    shown = {t.get_text(): t.get_window_extent() for t in figure.axes[0].texts}
    assert "San_Francisco" in shown and "Ouagadougou-Bur…" in shown
    assert all(b.x0 >= 0 and b.x1 <= figure.bbox.x1 for b in shown.values())


def test_one_node_has_a_plain_caption():
    from algoviz.chapters.mst import CHAPTER as mst

    graph, start, _ = algoviz.graph_from_text("A:")
    run = algoviz.capture_safely(mst.sources["Kruskal"], args=(graph, start))
    assert [f["label"] for f in run.frames] == ["finished: no steps to show"]


def test_bellman_ford_caption_and_variable_name_the_same_pass():
    from algoviz.chapters.shortest_path import CHAPTER as shortest_path

    names, edges, directed = algoviz.make_graph("sparse", 8)
    graph = algoviz.Graph(names, edges, directed=directed)
    frames = algoviz.capture_safely(
        shortest_path.sources["Bellman-Ford"], args=(graph, "A")).frames
    assert frames[-1]["label"].endswith("nothing changed, done")
    assert all(f["label"].startswith(f"pass {f['locals']['i']}:") for f in frames)


def _table(axes):
    """The texts in a drawn table and the colour of each cell."""
    from matplotlib.colors import to_hex

    return ([t.get_text() for t in axes.texts],
            [to_hex(cell.get_facecolor()) for cell in axes.patches])


def test_2d_lists_are_drawn_as_tables():
    from algoviz import draw

    loc = {"A": [3, 1], "table": [[1, None], [float("inf"), 4.5]],
           "row": 1, "col": 0}
    bars, table = draw.render_array({"locals": loc}).axes
    assert [t.get_text() for t in bars.texts] == ["3", "1"]
    texts, colors = _table(table)
    assert texts == ["1", "", "∞", "4.5", "row", "col"]
    assert colors == [draw.NODE_IDLE, draw.NODE_IDLE, draw.NODE_CURRENT,
                      draw.NODE_IDLE]

    # As the main array, and with rows of different lengths.
    loc = {"A": [[1], [], [2, 3]], "i": 2, "j": 1}
    texts, colors = _table(draw.render_array({"locals": loc}).axes[0])
    assert texts == ["1", "2", "3", "i", "j"]
    assert colors.index(draw.NODE_CURRENT) == 2

    # Below a tree, and as a list of tuples.
    tree = algoviz.bst_from([2, 1, 3]).snapshot()
    loc = {"tree": tree, "stack": [(tree.root, 0)]}
    assert _table(draw.render_tree({"locals": loc}).axes[1])[0] == ["2", "0"]


@pytest.mark.parametrize("size", [(1, 1), (0, 0), (3, 0), (40, 40), (1, 30)])
def test_tables_of_any_size_stay_inside(size):
    from algoviz import draw

    rows, columns = size
    figure = draw.render_array(
        {"locals": {"A": [1], "t": [[1234567890] * columns] * rows}})
    axes = figure.axes[1]
    figure.canvas.draw()
    box = axes.get_window_extent()
    for cell in axes.patches:
        edge = cell.get_window_extent()
        assert edge.x1 <= box.x1 and edge.y0 >= box.y0
    assert figure.get_figheight() < 10


@pytest.mark.parametrize("cursors, cell", [
    ({"row": 1, "col": 2, "i": 0, "j": 0}, (1, 2)),
    ({"i": 0, "j": 1, "r": 2}, (0, 1)),
    ({"r": 2, "c": 0}, (2, 0)),
    ({"l": 0, "r": 2}, (0, 2)),
    ({"i": 1}, None),
    ({"i": 1, "j": 3}, None),
])
def test_the_red_cell_comes_from_one_pair_of_names(cursors, cell):
    from algoviz import draw

    axes = draw.render_array(
        {"locals": {"A": [[0] * 3 for _ in range(3)], **cursors}}).axes[0]
    red = [i for i, c in enumerate(_table(axes)[1]) if c == draw.NODE_CURRENT]
    assert red == ([] if cell is None else [cell[0] * 3 + cell[1]])


def test_a_large_table_shows_the_part_around_the_current_cell():
    from algoviz import draw

    table = [[r * 1000 + c for c in range(100)] for r in range(100)]
    axes = draw.render_array(
        {"locals": {"A": [1], "t": table, "i": 60, "j": 99}}).axes[1]
    texts, colors = _table(axes)
    assert len(colors) == draw.MAX_CELLS ** 2
    assert texts[colors.index(draw.NODE_CURRENT)] == "60099"
    assert axes.get_title(loc="right") == (
        "showing rows 48–72 of 100, columns 75–99 of 100")


def test_a_table_and_bars_do_not_affect_each_other():
    from algoviz import draw

    # `k` stays on `A` when no other list is drawn as bars.
    bars, _ = draw.render_array(
        {"locals": {"A": [3, 1], "T": [[7]] * 9, "k": 1}}).axes
    assert "k" in [t.get_text() for t in bars.texts]
    # Bars are as wide as without the table.
    tree = algoviz.bst_from([2, 1, 3]).snapshot()
    for figure in (
            draw.render_array({"locals": {"A": [[1]], "D": [1, 2, 3], "T": [[1]] * 20}}),
            draw.render_tree({"locals": {"tree": tree, "D": [1, 2, 3], "T": [[1]] * 20}})):
        assert figure.axes[1].get_xlim() == (-0.75, 3.75)
    # A table is as tall as `A` as it is below it.
    tall = [draw.render_array({"locals": loc}).axes[at].bbox.height for loc, at in (
        ({"A": [[1]] * 20}, 0), ({"A": [1], "T": [[1]] * 20}, 1))]
    assert abs(tall[0] - tall[1]) < 1


def test_infinity_and_dollar_signs_can_be_drawn():
    import io

    from algoviz import draw

    inf = float("inf")
    tree = algoviz.bst_from([2, 1, 3]).snapshot()
    loc = {"A": [3, 1], "tree": tree, "dp": [0, inf, -inf], "t": [["$a_$", inf]]}
    for render in (draw.render_array, draw.render_tree):
        figure = render({"locals": loc})
        figure.savefig(io.BytesIO())
        texts = [t.get_text() for axes in figure.axes[1:] for t in axes.texts]
        assert texts[-5:] == ["0", "∞", "-∞", "$a_$", "∞"]


def test_the_tree_figure_gets_the_searched_value_and_the_whole_run():
    from algoviz import draw
    from algoviz.chapters.tree_search import CHAPTER as tree_search

    run, render = tree_search.run(
        "Splay Search", tree_search.sources["Splay Search"],
        algoviz.format_array(range(20, 0, -1)), "random", {"v": "5"})
    figures = [render(f) for f in run.frames]
    assert len({f.get_figheight() for f in figures}) == 1
    target = to_rgba(draw.NODE_TARGET)
    assert any(tuple(c) == target for f in figures
               for s in f.axes[0].collections for c in s.get_facecolor())


def test_tree_height_allows_for_a_growing_table():
    from algoviz import draw

    tree = algoviz.bst_from([2, 1, 3]).snapshot()
    frames = [{"locals": {"tree": tree, "stack": [(1, 2)] * n}} for n in (0, 5, 12)]
    layout = draw.tree_layout(frames)
    assert len({draw.render_tree(f, layout=layout).get_figheight()
                for f in frames}) == 1


def test_a_3d_list_is_reported_before_playing():
    """At every step, also on the tree pages and when it appears late."""
    from algoviz import chapters, draw

    source = "def run(tree):\n    yield\n    C = [[[1]]]\n    yield\n"
    run = algoviz.capture_safely(source, args=(algoviz.bst_from([1]),))
    draw.tree_layout(run.frames)
    refused = draw.check(run, "array")
    assert refused.frames == [] and "`C` is a 3D array" in refused.error
    fine = algoviz.capture_safely("def run(A):\n    yield", args=([[1]],))
    assert draw.check(fine, "array") is fine
    for name in ("array_sorting", "array_search", "tree_search", "tree_insert"):
        chapter = chapters.load(name)
        code = (f"def {chapter.entry}(*args):\n    yield\n"
                "    C = [[[1]]]\n    yield\n")
        run, _ = chapter.run(
            next(iter(chapter.algorithms)), code, "2, 1", "random", {"v": "1"})
        assert "`C` is a 3D array" in run.error, name


@pytest.mark.parametrize("render", ["render_array", "render_tree"])
def test_3d_lists_are_refused(render):
    from algoviz import draw

    loc = {"A": [1, 2], "tree": algoviz.bst_from([1]).snapshot(),
           "cube": [[[1]], []]}
    with pytest.raises(ValueError, match="`cube` is a 3D array.*3 or more"):
        getattr(draw, render)({"locals": loc})


# One of each structure, and a way to change it.
STRUCTURES = {
    "Graph": (lambda: algoviz.Graph("AB", [("A", "B")]),
              lambda graph: graph.remove_edge("A", "B")),
    "Node": (lambda: algoviz.bst_from([2, 1]).root,
             lambda node: setattr(node.left, "value", 0)),
    "Tree": (lambda: algoviz.bst_from([2, 1]),
             lambda tree: tree.insert_bst(3)),
}


@pytest.mark.parametrize("name", sorted(HELPERS.keys() - {"Edge"}))
def test_a_structure_is_recorded_as_it_was(name):
    import copy
    import dataclasses

    make, change = STRUCTURES[name]
    structure = make()
    view = algoviz.capture_safely(
        "def run(x):\n    yield\n", args=(structure,)).frames[0]["locals"]["x"]
    assert dataclasses.is_dataclass(view)
    before = copy.deepcopy(view)
    change(structure)
    assert view == before != structure.snapshot()


def test_a_structure_has_to_have_a_snapshot():
    from algoviz.structs import Structure

    class Misspelled(Structure):
        def snapshots(self):
            return None

    with pytest.raises(TypeError, match="snapshot"):
        Misspelled()


@pytest.mark.parametrize("change, message", [
    ({"figure": "arrray"}, "figure 'arrray' is not one of: 'array'"),
    ({"figure": {"Merge Sort": "array"}}, "algorithm 'Selection Sort' is not one of"),
    ({"cards": {"Mergesort": Card()}}, "the card for 'Mergesort' is not one of"),
    ({"card": Card(kind="shuffled")}, "kind 'shuffled' is not one of: 'random'"),
    ({"card": Card(options={"v": "1"})}, "option 'v' is not one of: none"),
    ({"entry": "run"}, "'Selection Sort' has no function called `run`"),
])
def test_a_wrong_name_in_a_chapter_lists_the_choices(change, message):
    import dataclasses

    with pytest.raises(ValueError) as error:
        dataclasses.replace(sorting_presets, **change)
    assert message in str(error.value)


@pytest.mark.parametrize("args, message", [
    (lambda name, values, options: values, "`args` has to return a tuple, not `list`"),
    (lambda name, values, options: (options["size"],), "no option called 'size'"),
])
def test_wrong_args_in_a_chapter_are_explained(args, message):
    import dataclasses

    chapter = dataclasses.replace(sorting_presets, args=args)
    with pytest.raises((TypeError, LookupError), match=message):
        chapter.run_card("Merge Sort")


def test_a_snapshot_has_to_be_a_view(monkeypatch):
    monkeypatch.setattr(algoviz.Tree, "snapshot", lambda self: None)
    run = algoviz.capture_safely("def run(t):\n    yield\n", args=(algoviz.Tree(),))
    assert "`Tree.snapshot()` has to return a `View`, not `NoneType`" in run.error


def test_a_figure_says_what_it_needs():
    run = algoviz.capture_safely("def run(A):\n    n = 1\n    yield\n", args=([1],))
    assert algoviz.draw.check(run, "array") is run
    refused = algoviz.draw.check(run, "tree")
    assert refused.frames == []
    assert "needs `Tree` or `Node`" in refused.error and "`A`, `n`" in refused.error


@pytest.mark.parametrize("body, message", [
    ("return None", "`broken` has to end with `return fig`"),
    ("return {}['speed']", "in `broken`, "),
])
def test_a_bug_in_a_figure_says_where_it_is(monkeypatch, capsys, body, message):
    from pathlib import Path

    from algoviz import draw, ui

    monkeypatch.setattr(draw, "RENDERERS", {})
    # Compiled as if it were in draw.py.
    space = {"figure": draw.figure}
    source = f"@figure('new', needs=list)\ndef broken(frame):\n    {body}\n"
    exec(compile(source, str(Path(draw.__file__)), "exec"), space)  # noqa: S102
    run = algoviz.capture_safely("def run(A):\n    yield\n", args=([1],))
    page = ui.viewport(run, 0, space["broken"], None, name="x").text
    assert message.replace("`", "") in page.replace("<b>", "").replace("</b>", "")
    assert "Traceback" in capsys.readouterr().err


def test_a_structure_built_on_another_can_be_used_too():
    from algoviz.chapter import _subclasses

    class Base:
        pass

    class Child(Base):
        pass

    class Grandchild(Child):
        pass

    assert list(_subclasses(Base)) == [Child, Grandchild]


def test_two_figures_cannot_have_one_name():
    from algoviz import draw

    def render_mine(frame):
        return None

    with pytest.raises(ValueError, match="`render_tree`: give `render_mine` another"):
        draw.figure("tree", needs=list)(render_mine)
    assert draw.RENDERERS["tree"] is draw.render_tree


@pytest.mark.parametrize("low, high, first", [(3, 12, 20), (3, 12, 1), (5, 2, 3), (4, 4, 4)])
def test_a_slider_has_to_fit(low, high, first):
    with pytest.raises(ValueError, match="the slider 'n' cannot go from"):
        Slider(low, high, first)


@pytest.mark.parametrize("chapter, algorithm, change, message", [
    ("array_sorting", "Merge Sort",
     lambda c: {"source": Values(Slider(1, 30, 6), longest=10)},
     "size 30: the input box refuses it: 30 elements is too many"),
    ("hashing", "Separate Chaining",
     lambda c: {"options": c.options | {"buckets": Slider(0, 24, 11)}},
     "buckets 0, v 2: ZeroDivisionError"),
])
def test_validate_tries_the_ends_of_each_slider(chapter, algorithm, change, message):
    import dataclasses

    chapter = chapters.load(chapter)
    chapter = dataclasses.replace(chapter, **change(chapter))
    assert message in " ".join(algorithm_problems(chapter, algorithm))


def test_validate_draws_the_steps_in_between(monkeypatch):
    from algoviz import draw

    chapter = chapters.load("mst")
    seen = []

    def breaks_on_the_third(frame, *args, **kwargs):
        seen.append(frame)
        if len(seen) == 3:
            raise KeyError("oops")
        return draw.plt.figure()

    monkeypatch.setattr(draw, "renderer", lambda *_: breaks_on_the_third)
    found = " ".join(algorithm_problems(chapter, "Prim"))
    assert "on the home page's input, step 3 of 7: KeyError: 'oops'" in found


def test_validate_finds_runs_too_long_for_a_gif(monkeypatch):
    import dataclasses

    chapter = chapters.load("array_sorting")
    source = dataclasses.replace(chapter.source, size=Slider(3, 20, 5))
    chapter = dataclasses.replace(chapter, source=source)
    found = " ".join(algorithm_problems(chapter, "Selection Sort"))
    assert "input of size 20: 210 steps, but a downloaded GIF holds 100" in found


def algorithm_chapter(tmp_path, code, **change):
    """A chapter whose only algorithm is ``code``."""
    import dataclasses
    from types import SimpleNamespace

    path = tmp_path / "mine.py"
    path.write_text(code)
    chapter = chapters.load(change.pop("like", "hashing"))
    return dataclasses.replace(chapter, algorithms={
        "Mine": SimpleNamespace(__file__=str(path), run=None, sort=None)}, cards={}, **change)


def test_validate_tries_the_sliders_together(tmp_path):
    # Too long only where neither slider is at an end.
    chapter = algorithm_chapter(tmp_path, """
def run(A, v, nbuckets):
    buckets = [[] for _ in range(nbuckets)]
    for i in range(130 if len(A) == 9 and nbuckets == 7 else 3):
        buckets[0] = [i]
        yield
""")
    found = " ".join(algorithm_problems(chapter, "Mine"))
    assert "input of size 9, buckets 7, v 2: 130 steps" in found


def test_validate_finds_values_that_are_not_recorded(tmp_path):
    chapter = algorithm_chapter(tmp_path, """
from fractions import Fraction

def sort(A):
    A[:] = [Fraction(v, 3) for v in A]
    yield
""", like="array_sorting", figure="array")
    found = " ".join(algorithm_problems(chapter, "Mine"))
    assert "`A` holds something that is not recorded, and shows as <opaque>" in found


def test_validate_warns_about_wide_code(tmp_path, monkeypatch):
    fits, wide = "#" * EDITOR_WIDTH, "#" * (EDITOR_WIDTH + 1)
    chapter = algorithm_chapter(tmp_path, f"{fits}\n{wide}\n{fits}\n{wide}\n")
    monkeypatch.setattr(chapters, "load", lambda name: chapter)
    [warning] = warnings("mine")
    assert warning.startswith("Mine: ") and warning.endswith(": 2, 4")


@pytest.mark.parametrize("n", [3, 10])     # a long chain is folded
def test_every_entry_equal_to_the_item_is_red(n):
    from matplotlib.colors import to_rgba

    from algoviz import draw

    fig = draw.render_buckets({"locals": {"buckets": [[7, 3] + [7] * (n - 2), [7]],
                                          "b": 0, "item": 7}})
    red = [patch for patch in fig.axes[0].patches
           if patch.get_facecolor() == to_rgba(draw.NODE_CURRENT)]
    shown = [text.get_text() for text in fig.axes[0].texts if text.get_color() == "white"]
    assert set(shown) == {"7"} and len(red) == len(shown) + 1     # and the bucket


def test_steps_are_numbered_and_all_in_one_picture(monkeypatch):
    from utils import steps

    texts = []
    monkeypatch.setattr(steps.ImageDraw.ImageDraw, "text",
                        lambda self, at, text, **_: texts.append(text))
    run, render = chapters.load("array_sorting").run_card("Merge Sort")
    same = [run.frames[0]] * 30     # equal steps still get their own numbers
    page = steps.sheet(same, render)
    assert len(texts) == steps.MOST and page.width == steps.COLUMNS * steps.WIDTH
    numbers = [int(text.split("/")[0]) for text in texts]
    assert numbers == sorted(set(numbers)) and numbers[0] == 1 and numbers[-1] == 30


def test_steps_does_not_cut_captions(monkeypatch):
    from utils import steps

    texts = []
    monkeypatch.setattr(steps.ImageDraw.ImageDraw, "text",
                        lambda self, at, text, **_: texts.append(text))
    run, render = chapters.load("array_sorting").run_card("Merge Sort")
    caption = "a long caption that goes on " * 4
    short, long = (steps.sheet([{**run.frames[0], "label": label}], render)
                   for label in ("short", caption))
    assert " ".join(texts[1].split()) == "1/1 " + caption.strip()
    assert max(map(len, texts[1].splitlines())) <= 52 and long.height > short.height


def test_steps_draws_the_pages_input_and_the_ends_of_each_slider():
    from utils.steps import page_runs

    hashing, walks = chapters.load("hashing"), chapters.load("graph_traversal")
    runs = {ending: run for ending, run, _ in page_runs(hashing, "Separate Chaining")}
    assert set(runs) == {"page", "n_3", "n_18", "buckets_2", "buckets_24"}
    assert len(runs["buckets_2"].frames[0]["locals"]["buckets"]) == 2
    # The page starts with a kind that this algorithm refuses, so the card's is used.
    assert all(run.frames and not run.error
               for _, run, _ in page_runs(walks, "Topological Sort"))


def test_the_notebook_starts_with_fresh_imports():
    """An edit to structs.py would otherwise leave old classes in the other files."""
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).parent.parent
    code = """
import ast, sys
import algoviz.structs, algoviz.capture
old = algoviz.structs
cell = ast.parse(open("notebooks/chapter.py").read()).body[3]
body = ast.Module([n for n in cell.body if not isinstance(n, ast.Return)], [])
exec(compile(body, "cell", "exec"), {})
new = sys.modules["algoviz.structs"]
assert new is not old
assert sys.modules["algoviz.capture"].Structure is new.Structure
"""
    done = subprocess.run([sys.executable, "-c", code], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_recursive_calls_form_a_tree():
    from algoviz import chapters

    run, _ = chapters.load("recursion").run_card("Merge Sort Calls")

    def parts(node):
        return [node.keys, *map(parts, node.children)]

    assert parts(run.frames[-1]["calls"][0].root) == [
        [1, 2, 3, 4, 5, 6, 7, 8],
        [[2, 3, 5, 6], [[2, 5], [[5]], [[2]]], [[3, 6], [[6]], [[3]]]],
        [[1, 4, 7, 8], [[1, 4], [[1]], [[4]]], [[7, 8], [[8]], [[7]]]]]


def test_steps_know_which_lines_ran():
    source = """
def run(A):
    small = 0
    for i in range(len(A)):
        if A[i] < A[small]:
            small = i
        yield
"""
    frames, _ = algoviz.capture(source, args=([2, 3, 1],))
    assert [frame["line"] for frame in frames] == [7, 7, 7]
    assert [frame["ran"] for frame in frames] == [[3, 4, 5, 7], [4, 5, 7], [4, 5, 6, 7]]
