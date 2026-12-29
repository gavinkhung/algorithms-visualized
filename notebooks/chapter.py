import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium", css_file="../algoviz/notebook.css")


@app.cell
def _():
    import os
    import sys

    # Import these afresh, so that after an edit no file still uses an old class.
    for _name in list(sys.modules):
        if _name.split(".")[0] in ("algoviz", "pseudocode"):
            del sys.modules[_name]

    import pseudocode  # so that marimo notices edits to the algorithms
    from algoviz import chapters, ui
    # The build replaces this line with one chapter, so that marimo packs its files.
    chapter = chapters.load(os.environ.get("CHAPTER", "array_sorting"))

    return chapter, ui


@app.cell
def _(chapter, set_step, ui):
    algo, shape, options = ui.inputs(chapter, set_step)
    return algo, options, shape


@app.cell
def _(chapter, set_step, shape, ui):
    box = ui.input_box(chapter, shape, set_step)
    return (box,)


@app.cell
def _(algo, chapter, ui):
    code = ui.editor(chapter.sources[algo.value])
    return (code,)


@app.cell
def _(algo, box, chapter, code, options, shape):
    run, render = chapter.run(
        algo.value, code.value, box.value, shape.value["kind"], options.value)
    return render, run


@app.cell
def _(ui):
    # The step counter, whether it is playing, and the buttons that move it.
    get_step, set_step = ui.mo.state(0)
    get_playing, set_playing = ui.mo.state(False)
    speed, steps = ui.playback_controls(set_step, get_playing, set_playing)
    return get_playing, get_step, set_playing, set_step, speed, steps


@app.cell
def _(get_playing, set_playing, speed, steps, ui):
    # Re-runs when stepping pauses, so the switch shows as off.
    transport = ui.transport(get_playing, set_playing, steps, speed)
    return (transport,)


@app.cell
def _(get_playing, speed, ui):
    # Only exists while playing, so a paused notebook runs no Python. Not in the
    # cell above: marimo does not re-run a switch's own cell when it is flipped.
    timer = ui.timer(get_playing(), speed)
    return (timer,)


@app.cell
def _(get_playing, get_step, run, set_playing, set_step, timer, ui):
    # The only cell that reads `timer`; each tick re-runs it.
    ui.heartbeat(get_playing(), timer, run.frames, get_step, set_step, set_playing)
    return


@app.cell
def _(algo, box, chapter, code, get_step, options, render, run, shape, transport, ui):
    ui.page(chapter, algo, shape, options, box, code, run, render, get_step(), transport)
    return


if __name__ == "__main__":
    app.run()
