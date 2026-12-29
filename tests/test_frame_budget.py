"""Every example the pages' controls can generate fits in one GIF.

Runs every algorithm on every kind of input at the slider's largest size, and
checks the longest run against ``ui.DOWNLOAD_GIF_FRAMES``.
"""

from __future__ import annotations

import pytest

from algoviz import chapters
from algoviz.ui import DOWNLOAD_GIF_FRAMES


def hashing_options(algorithm, values):
    # The longest runs have a full table to probe or two long chains.
    n = len(values)
    for v in (2, 99, values[-1]):
        for buckets in (n, n + 1) if "Probing" in algorithm else (2,):
            yield {"v": str(v), "buckets": buckets}


# Options to try where the first ones may not give the longest run.
OPTIONS = {
    "array_search": lambda algorithm, values: [
        {"v": str(v)} for v in
        (range(len(values)) if algorithm == "Quickselect" else (0, 7, 99))],
    "hashing": hashing_options,
    "tree_search": lambda algorithm, values: [
        {"v": str(v)} for v in range(-1, len(values) + 2)],
}


@pytest.mark.parametrize("name", chapters.names())
def test_largest_example_fits_in_a_gif(name):
    chapter = chapters.load(name)
    source, size = chapter.source, chapter.source.size
    first = {key: spec.first for key, spec in chapter.options.items()}
    # Which values collide in a hash table depends on the size.
    sizes = range(size.low, size.high + 1) if name == "hashing" else [size.high]
    for algorithm, code in chapter.sources.items():
        longest = 0
        for kind in source.kinds:
            for n in sizes:
                text = source.example(kind, n)
                tried = OPTIONS.get(name, lambda *_: [first])
                for options in tried(algorithm, source.read(text, kind)):
                    # Some graph algorithms refuse some shapes.
                    run, _ = chapter.run(algorithm, code, text, kind, options)
                    assert run.frames or name in ("graph_traversal", "mst"), run.error
                    longest = max(longest, len(run.frames))
        assert 0 < longest <= DOWNLOAD_GIF_FRAMES, (
            f"{algorithm}: the largest example takes {longest} frames, more than a "
            f"downloaded GIF holds ({DOWNLOAD_GIF_FRAMES}). Lower its size slider.")
