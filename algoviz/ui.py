"""marimo widgets and the layout of a chapter's page.

The only module in the package that imports marimo.
"""

from __future__ import annotations

import html
import io
import re
import traceback
from pathlib import Path

import marimo as mo

from .capture import numbers_in
from .draw import CannotDraw, color_for, number_text

SPEEDS = ["0.1s", "0.25s", "0.5s", "1s"]


def playback_controls(set_step, get_playing, set_playing):
    """Return ``speed, steps``.

    ``speed`` is the auto-play interval; it must be bound to a notebook
    variable because another cell reads it. ``steps`` holds the step buttons,
    which keeps them alive. Stepping by hand pauses auto-play.
    """

    def step(by):
        def press(_):
            if get_playing():
                set_playing(False)
            set_step(lambda v: max(v + by, 0))

        return press

    restart = mo.ui.button(label="restart", on_change=lambda _: set_step(0))
    # Non-breaking characters, so narrow screens wrap whole buttons rather
    # than splitting their labels.
    prev = mo.ui.button(label="\u2039\u00a0step", on_change=step(-1), tooltip="\u2190 key")
    nxt = mo.ui.button(label="step\u00a0\u203a", on_change=step(1), tooltip="\u2192 key")
    speed = mo.ui.dropdown(options=SPEEDS, value="0.25s", label="speed")
    steps = [restart, prev, nxt]
    return speed, steps


def transport(get_playing, set_playing, steps, speed):
    """The playback row: auto-play switch, speed, then the step buttons.

    Call this from its own cell: it reads ``get_playing``, so pausing re-runs
    it and redraws the switch as off.
    """
    play = mo.ui.switch(
        label="auto\u2011play", value=get_playing(), on_change=set_playing
    )
    # Nested, so that the buttons stay together when the row wraps.
    return mo.hstack(
        [play, speed, mo.hstack(steps, justify="start", gap=1)],
        justify="start", align="center", wrap=True, gap=1
    )


def timer(playing, speed):
    """A timer that ticks every ``speed`` while playing, else ``None``.

    Call this from its own cell, not the switch's: marimo does not re-run a
    cell when its own control changes the state it reads. The timer only exists
    while playing, so a paused notebook runs no Python between clicks.
    """
    if not playing:
        return None
    return mo.ui.refresh(default_interval=speed.value)


def heartbeat(playing, tick, frames, get_step, set_step, set_playing):
    """Advance one frame per tick while playing; return the hidden timer.

    Call this from its own cell, the only one that reads ``tick`` (the
    ``timer``); every tick re-runs it. The step is only set when it changes,
    because marimo's setter always triggers an update. A step past the last
    frame is clamped back. Reaching the last frame pauses, which removes the
    timer; switching auto-play on at the last frame starts over. A run with
    one frame has nothing to play, so it pauses at once.
    """
    if frames:
        current, last = get_step(), len(frames) - 1
        if current > last:
            set_step(last)
        elif playing and last == 0:
            set_playing(False)
        elif playing and current == last:
            set_step(0)
        elif playing:
            set_step(current + 1)
            if current + 1 == last:
                set_playing(False)
    # The timer has to be on the page to tick, but its button is not needed.
    # The wrapper stays while paused: marimo gives any output some height, so
    # dropping it would move the controls each time playing starts or stops.
    shown = "" if tick is None else tick
    return mo.Html(f"<div style='display:none'>{shown}</div>")


def variables(numbers):
    """Number locals as one line, coloured like their pointers.

    The values are in the code font because Georgia's 0 looks like an "o".
    """
    return " &nbsp; ".join(
        f"<b style='color:{color_for(k)}'>{k}</b>=<code>{number_text(v)}</code>"
        for k, v in numbers.items()
    )


def _png(figure):
    """A figure's PNG at its full canvas size.

    Not cropped to its contents, so every frame of a run has the same size.
    """
    buf = io.BytesIO()
    figure.savefig(buf, format="png", bbox_inches=None, dpi=figure.dpi)
    return buf.getvalue()


# Most frames in a downloaded GIF; longer runs are sampled. The notebooks'
# size controls stay within it (tests/test_frame_budget.py).
DOWNLOAD_GIF_FRAMES = 100


def slug(name):
    """``name`` as it is written in links and file names."""
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")


def downloads(png, frames, renderer, step, name):
    """"Download frame (PNG)" and "Download animation (GIF)" buttons.

    The GIF is built when its button is clicked.
    """
    from .anim import gif_bytes

    stem = slug(name) or "visualization"
    return mo.hstack([
        mo.download(
            data=png, filename=f"{stem}-step-{step}.png",
            mimetype="image/png", label="Download frame (PNG)"),
        mo.download(
            data=lambda: gif_bytes(frames, renderer, limit=DOWNLOAD_GIF_FRAMES)[0],
            filename=f"{stem}.gif",
            mimetype="image/gif", label="Download animation (GIF)"),
    ], justify="start", wrap=True, gap=1)


def _message(text):
    """An error message, monospaced and wrapping, with `names` in bold."""
    shown = re.sub(r"`([^`]+)`", r"<b>\1</b>", html.escape(text))
    return mo.Html(
        "<pre style='white-space:pre-wrap;overflow-wrap:anywhere;margin:0'>"
        f"{shown}</pre>"
    )


def _located(exc):
    """The message of ``exc`` and, for a bug in a figure, the line it is on."""
    if isinstance(exc, CannotDraw):
        return str(exc)
    traceback.print_exception(exc)  # the whole story, in the terminal
    here = Path(__file__).parent
    at = [step for step in traceback.extract_tb(exc.__traceback__)
          if Path(step.filename).parent == here][-1]
    return (f"{type(exc).__name__}: {exc}\n"
            f"in `{at.name}`, {Path(at.filename).name} line {at.lineno}: {at.line}")


def error_panel(message):
    """Shown instead of the figure, for bad input as well as bad code."""
    return mo.vstack([mo.md("**Couldn't run this:**"), _message(message)])


def controls(*items):
    """A row of inputs that wraps in a narrow pane."""
    return mo.hstack(list(items), justify="start", wrap=True, gap=1)


def two_pane(left, right):
    """Controls beside the figure; below it when the page is narrow.

    ``wrap-reverse`` puts the figure first once the panes stack. It also flips
    the vertical axis, so ``flex-end`` aligns the panes at the top.
    """
    pane = "flex:1 1 340px;min-width:0"
    return mo.Html(
        "<div style='display:flex;flex-wrap:wrap-reverse;"
        "align-items:flex-end;gap:2rem'>"
        f"<div style='{pane}'>{mo.as_html(left).text}</div>"
        f"<div style='{pane}'>{mo.as_html(right).text}</div></div>"
    )


def editor(source):
    # Tab indents inside the editor, so say how to leave it by keyboard.
    return mo.ui.code_editor(
        value=source.strip() + "\n", language="python", max_height=480,
        label="Edit the algorithm (Esc, then Tab, to leave)",
    )


def chooser(options, value, label, set_step):
    """A dropdown that rewinds playback whenever the selection changes."""
    return mo.ui.dropdown(
        options=list(options),
        value=value,
        label=label,
        on_change=lambda _: set_step(0),
    )


def slider(start, stop, value, label, set_step):
    return mo.ui.slider(start, stop, value=value, label=label, show_value=True,
                        on_change=lambda _: set_step(0))


def text(value, label, set_step):
    """A one-line box. For a number, read it with ``algoviz.parse_number``:
    marimo's own number box rounds what is typed without saying so."""
    return mo.ui.text(value=value, label=label, on_change=lambda _: set_step(0))


def array_source(pattern, size, set_step, label="array", top=None):
    """Editable array, filled from the pattern and size controls.

    ``top`` is passed to :func:`algoviz.make_array`.

    Build it in a cell that reads ``pattern`` and ``size`` so changing them
    replaces the text.
    """
    from .inputs import format_array, make_array

    return mo.ui.text(
        value=format_array(make_array(pattern.value, size.value, top)),
        label=label,
        full_width=True,
        on_change=lambda _: set_step(0),
    )


def ordered_list(items, label):
    """A sequence in the order it was produced, such as a visit order."""
    items = list(items or [])
    if not items:
        return mo.md(f"**{label}:** _(empty)_")
    body = " &rarr; ".join(f"`{item}`" for item in items)
    return mo.md(f"**{label}** ({len(items)}): {body}")


def mapping(pairs, label):
    """A node-to-value table on one line, showing infinity as ∞."""
    if not pairs:
        return mo.md(f"**{label}:** _(empty)_")
    if not isinstance(pairs, dict):
        # Edited code may keep a list instead.
        return mo.md(f"**{label}:** `{pairs}`")
    cells = []
    for key in sorted(pairs, key=str):
        value = pairs[key]
        if value == float("inf"):
            shown = "∞"
        else:
            shown = number_text(value)
        cells.append(f"`{key}={shown}`")
    return mo.md(f"**{label}:** " + " &nbsp; ".join(cells))


def graph_source(shape, size, set_step):
    """Editable adjacency list, filled from the shape and size controls.

    Returns ``(field, directed)``; the shape decides whether it is directed.
    """
    from .inputs import format_adjacency, make_graph

    nodes, edges, directed = make_graph(shape.value, size.value)
    field = mo.ui.text_area(
        value=format_adjacency(nodes, edges, directed),
        label="adjacency list",
        rows=9,
        full_width=True,
        on_change=lambda _: set_step(0),
    )
    return field, directed


def color_key(colors):
    """What the colours in a figure mean, from ``{meaning: colour}``."""
    return mo.Html("<p style='margin:0'>" + " &emsp; ".join(
        "<span style='display:inline-block;width:0.7em;height:0.7em;"
        f"border-radius:50%;background:{color}'></span>&nbsp;{meaning}"
        for meaning, color in colors.items()) + "</p>")


def viewport(run, step, renderer, transport, name, extra=None, key=None):
    """The right-hand pane: an error, or the current frame and its controls.

    ``run`` comes from ``capture_safely``. ``renderer`` and ``extra`` take the
    current frame; ``extra`` returns more output to show below it. ``name``
    names the downloaded files. ``key`` is for :func:`color_key`.
    """
    frames, total = run.frames, len(run.frames)
    if not frames:
        return error_panel(run.error)
    idx = min(max(step, 0), total - 1)
    frame = frames[idx]
    # Presets build labels with str(), which shows a float's rounding noise.
    label = re.sub(r"\d+\.\d{12,}", lambda m: number_text(float(m[0])),
                   frame["label"] or "").replace("->", "→")
    try:
        # Saving can fail too: it is when the text is laid out.
        png = _png(renderer(frame))
    except Exception as exc:  # noqa: BLE001
        return mo.vstack([
            transport, error_panel(f"Nothing to draw at step {idx + 1}: {_located(exc)}")])
    try:
        values = variables(numbers_in(frame))
    except ValueError as exc:
        # A whole number too long for Python to print.
        values = html.escape(f"Can't show the values here: {exc}")
    caption = f"<b>{html.escape(label)}</b> &nbsp;&nbsp; " if label else ""
    panel = [
        transport,
        mo.image(
            io.BytesIO(png),
            alt=html.escape(f"Step {idx + 1} of {total}"
                            + (f": {label}" if label else "")),
            width="100%",
            style={"display": "block", "max-width": "100%", "height": "auto"},
        ),
        *([color_key(key)] if key else []),
        mo.md(f"**Step {idx + 1} / {total}**"
              + (" (stopped here: is a loop endless?)" if run.truncated else "")),
        # Wrapped in one <p> so the readout stays on one line.
        mo.Html(f"<p style='margin:0'>{caption}{values}</p>"),
        # For the script in utils/loading.html that marks these lines in the editor.
        mo.Html(f"<span class='algoviz-lines' hidden data-line='{frame.get('line', 0)}' "
                f"data-ran='{','.join(map(str, frame.get('ran', ())))}'></span>"),
    ]
    if extra is not None:
        # Edited code can put anything in the variables this reads.
        try:
            panel.append(extra(frame))
        except Exception as exc:  # noqa: BLE001
            panel.append(_message(f"Can't show the values here: {exc}"))
    panel.append(downloads(png, frames, renderer, idx + 1, name))
    if run.error:
        panel.append(mo.callout(
            mo.vstack([
                mo.md(f"**Your code stopped after step {total}.** The last "
                      "frame shows the state just before."),
                _message(run.error),
            ]),
            kind="danger",
        ))
    if run.warning:
        panel.append(mo.callout(mo.md(run.warning), kind="warn"))
    return mo.vstack(panel).style({"overflow": "hidden"})


def inputs(chapter, set_step):
    """``(algo, shape, options)``: the menu, what fills the input box, and the rest.

    ``options`` is apart so that changing one keeps what is typed in the box.
    """
    from .chapter import Slider

    def control(spec):
        if isinstance(spec, Slider):
            return slider(spec.low, spec.high, spec.first, spec.label, set_step)
        return text(spec.first, spec.label, set_step)

    # A link can ask for one: /array-sorting/?algorithm=merge-sort
    asked = mo.query_params().get("algorithm")
    names = list(chapter.algorithms)
    first = next((name for name in names if slug(name) == asked), names[0])
    source = chapter.source
    return (
        chooser(names, first, "algorithm", set_step),
        mo.ui.dictionary({
            "kind": chooser(source.kinds, source.first, source.kind_label, set_step),
            "size": control(source.size)}),
        mo.ui.dictionary({name: control(s) for name, s in chapter.options.items()}),
    )


def input_box(chapter, shape, set_step):
    """The editable input, filled from the ``shape`` controls."""
    source, lines = chapter.source, chapter.source.lines
    example = source.example(shape.value["kind"], shape.value["size"])
    more = dict(value=example, label=source.label, full_width=True,
                on_change=lambda _: set_step(0))
    return mo.ui.text(**more) if lines == 1 else mo.ui.text_area(rows=lines, **more)


def page(chapter, algo, shape, options, box, code, run, render, step, transport):
    """The whole page: the inputs on the left, the figure on the right."""
    figure = chapter.figure_for(algo.value)
    left = mo.vstack([
        controls(algo, mo.md(f"figure: `{figure}`")),
        controls(*shape.elements.values(), *options.elements.values()),
        box,
        code,
    ])
    # The names above the bars already say what an array's colours mean.
    key = None if figure == "array" else chapter.key
    return two_pane(left, viewport(
        run, step, render, transport, name=algo.value, key=key, extra=chapter.readout))
