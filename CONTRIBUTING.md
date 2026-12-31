# Contributing

The [README](README.md) has the setup. This is how to add to the site, and how to check
your work.

## What do you need to add?

Stop at the first line that fits:

1. **An existing chapter covers the topic.** Add an algorithm to it.
2. **A list, a dict, a `Tree` or a `Graph` can hold the data.** Add a chapter that uses a
   figure that already exists.
3. **It has to look different.** Add a figure too.
4. **It needs its own kind of object.** Add a data structure too.

## Add an algorithm

1. Write it in `pseudocode/<topic>/<name>.py`. It is a generator: change the input
   in place, and `yield` at each step to show. `yield "swap"` also shows a caption.
   Copy the function name and arguments from the other files in that folder. In a new
   folder, call it `run`.
2. Add it to the import and to `algorithms` in `algoviz/chapters/<chapter>.py`.
3. Write about it on the chapter's page, `book/<chapter>.md`.
4. Test its answers in `tests/test_domains.py`, unless a test there already runs every
   algorithm of the chapter.
5. Optionally, add a card to `book/index.md`, with the name in the menu as its header. The
   build makes its animation, `book/gifs/<chapter>_<name in the menu>.gif`, in lower case
   with underscores.

A run can take at most 100 steps, which is what a downloaded GIF holds. `make validate`
checks this with every combination of the sliders.

### Variable names the figures look for

The figures are drawn from the local variables at each `yield`. A different name
still runs, but is not drawn or coloured.

With arrays, a whole number is drawn as a pointer if it could be a position. If yours is a
count or a distance, such as a `gap`, add its name to `VALUE_NAMES` in `algoviz/draw.py`
and to this table.

| Figure | Names |
| --- | --- |
| Arrays | `A` is the main row, or without an `A`, the first list the function takes. Every other list gets a row below it. Whole numbers are pointers into `A`, or for `k` and `t` into the other lists. These are not pointers: `v`, `val`, `value`, `key`, `pivot`, `tmp`, `temp`, `target`, `row` and `col`. `l` or `lo` is where in `A` the other lists start. |
| 2D arrays | Any list of lists or tuples is drawn as a table. The red cell is at the first of these pairs that is defined: `row` and `col`, `i` and `j`, `r` and `c`, or `l` and `r`. Only 25 rows and columns around it are drawn. The names for green and amber nodes below also colour cells, if they hold `(row, column)` pairs. Arrays with 3 or more dimensions show an error. |
| Trees | Any `Tree`. `node`, `cur` or `current` is the red node. Every list gets a row below. |
| Heaps | `A` is the heap, and `n` is how many of its values are in it. `x` is the position of the red node. |
| Recursive calls | Any function that calls itself. `l` or `lo` and `h` or `hi` say which part of `A` a call works on. Without them, a call shows its first number or name. |
| Hash tables | `buckets` is the table: a list of lists for chaining, or a flat list for probing. `b`, `idx` or `slot` is the red bucket, and the entries equal to `item` in its chain are red too. |
| Graphs | Any `Graph`, with the names below. A list of lists gets a table below. |

| In a graph | Names, first match wins |
| --- | --- |
| Red node | `node`, `current`, `take_next`, `u` |
| Green nodes | `visited`, `reached`, `done`, `in_tree`, `ordering` |
| Amber nodes | `frontier`, `not_visited`, `all_prereqs_met`, `queue`, `stack`, `on_stack` |
| Red edge | `edge` |
| Dark edges | `MST_edges`, `tree_edges`, `path`, `chosen` (all of them), and the links in `pred`, `parent` or `prev` |
| Distance under each node | `dist`, `distance`, `d` |

## Add a chapter

1. Write its algorithms in `pseudocode/<topic>/`.
2. Describe it in `algoviz/chapters/<chapter>.py`. This is Tree Insertion, without
   its imports:

   ```python
   CHAPTER = Chapter(
       algorithms={"BST Insert": bst, "AVL Insert": avl, "2–3 Insert": two_three},
       figure="tree",
       source=Values(Slider(3, 12, 8), longest=MAX_TREE_KEYS),
       args=lambda name, values, options: (Tree(), values),
       key={"current": draw.NODE_CURRENT},
   )
   ```

   `Chapter` in `algoviz/chapter.py` lists everything else it can have, such as
   more controls, a warning, or text below the figure.

   - **A second input,** such as weights: add a `Box` to `options` and read it in `args`, with
     `number` for one number or `parse_array` from `algoviz/inputs.py` for a list. A
     `ValueError` there is shown to the reader.
3. Write its page, `book/<chapter>.md`, with an `<iframe>` of
   `/embed/<chapter>.html`, and add it to `book/myst.yml` and `book/index.md`.

The notebook, the animations and the tests find the chapter by themselves. Every
chapter uses the one notebook, `notebooks/chapter.py`.

## Add a data structure

Lists and dicts need nothing: algorithms can use them as they are. For anything else:

1. In `algoviz/structs.py`, write a subclass of `Structure`. Its `snapshot()` returns a
   view, which says exactly what a figure needs. To use a figure that already exists,
   return its view: `TreeView`, `NodeView` or `GraphView`.
2. Export it in `algoviz/__init__.py`.
3. In `STRUCTURES` in `tests/test_algoviz.py`, add an example of it and a way to change
   it. Every subclass of `Structure` needs one, also a class for its nodes.

A class for its nodes also needs `in_every_frame = False`, as `Node` has. The figure then
gets only the nodes that the current function holds.

Algorithms can then use it without importing it. If it needs a new figure too, write its
view next to the others: a dataclass that is a subclass of `View`, named after the
structure, such as `ListNodeView` for a `ListNode`.

## Add a kind of figure

Write a function in `algoviz/draw.py` that takes one step and returns a matplotlib figure:

```python
@figure("tree", needs=TreeView)
def render_tree(frame):
    fig, ax = plt.subplots()
    ...
    return fig
```

The name is what a chapter's `figure` says. `needs` is what it draws: `list`, `dict` or a
view. It finds that in `frame["locals"]`, a list or dict by its name and a data structure
by its view. If it needs to know about the whole run, or the values a chapter wants to
`highlight`, pass that to it in `renderer`, as the tree figure does. Use this to keep the
picture the same size at every step, or it jumps as the run plays.

Add the variable names it looks for to [the table](#variable-names-the-figures-look-for).

## Try it as you go

```bash
make notebook CHAPTER=mst
```

- **An algorithm:** edit it on the page, and the picture follows. The page does not save
  it, so copy it to its file in `pseudocode/` when it works.
- **Any other file:** save it, and the notebook marks its cells as out of date. Press the
  run button at the bottom right.

## Check it

1. Look for mistakes in one chapter. This takes up to a minute:

   ```bash
   make validate CHAPTER=mst
   ```

   It runs every algorithm of the chapter on every kind of input, with every combination of
   the sliders, and lists what is wrong. It draws every step on the home page's input, and
   three steps with each slider at its ends. A line with a `!` is only a warning: code that
   is too wide for the page's editor. Without `CHAPTER` it checks all of them.
2. Look at the steps. This puts up to 24 of them in one picture for each algorithm, in
   `build/steps/`. There is one for the home page's input, one for the input that the page
   starts with (`_page`), and a smaller one for each end of a slider, such as `_n_12`:

   ```bash
   make steps CHAPTER=mst
   ```

3. `make test` runs every test, and the first check on every chapter.
4. `make dev` builds the site. Open your page and step through it.

The notebook shows most of the same messages as you work, and the terminal has the full
error for a bug in a figure. A pull request runs the tests and the build again.

## What only you can check

- **Variable names.** A figure ignores the ones it does not know, without an error.
  [This table](#variable-names-the-figures-look-for) lists the ones it does.
- **The picture.** Is each `yield` a step worth seeing, and does the picture show what
  changed? Look for pointers and values left over from an earlier part of the algorithm.
  To drop them, move the next part to its own function and call it with `yield from`: only
  the variables of the function that yields are drawn, and any `Tree` or `Graph`.
- **The home page card.** Nothing checks that a new chapter has one in `book/index.md`.
