"""Every sorting algorithm runs, sorts, and its last step draws."""

from algoviz.chapters.array_sorting import CHAPTER


def test_sorting_algorithms_sort_and_draw():
    for name, source in CHAPTER.sources.items():
        run, render = CHAPTER.run(name, source, "3, 1, 2", "random", {})
        assert run.error is None, f"{name}: {run.error}"
        last = run.frames[-1]
        assert last["locals"]["A"] == [1, 2, 3], name
        render(last)
