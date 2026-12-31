"""Turn captured frames into an animated GIF.

Each frame is rendered to its own image, then the images are joined with
Pillow.
"""

from __future__ import annotations

import io

from PIL import Image

# Longer runs are sampled down to this many frames.
MAX_GIF_FRAMES = 120


def thin(frames, limit=MAX_GIF_FRAMES):
    """Evenly sample ``frames`` down to ``limit``, keeping the last frame."""
    total = len(frames)
    if total <= limit:
        return list(frames)
    step = total / float(limit)
    picked = [frames[int(i * step)] for i in range(limit)]
    if picked[-1] is not frames[-1]:
        picked[-1] = frames[-1]
    return picked


def to_gif(frames, path, renderer, fps=6, limit=MAX_GIF_FRAMES, size=None):
    """Write ``frames`` to ``path`` as an animated GIF.

    Returns the number of frames written.
    """
    data, count = gif_bytes(frames, renderer, fps, limit, size)
    with open(path, "wb") as fh:
        fh.write(data)
    return count


def rendered(frames, renderer):
    """An image of each frame, at the size its figure was drawn.

    ``renderer`` takes a frame and returns a matplotlib figure. The images stay
    compressed until :func:`pad` uses them, so a whole chapter's runs fit in memory.
    """
    images = []
    for frame in frames:
        fig = renderer(frame)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=fig.dpi)
        buf.seek(0)
        images.append(Image.open(buf))
    return images


def extent(images):
    """The ``(width, height)`` that holds every image."""
    return max(im.width for im in images), max(im.height for im in images)


def pad(images, size=None):
    """The images on one canvas each, all of them the same size.

    A run can change figure size (merge sort's second row appears with its first
    merge), and a GIF needs one canvas: pad every frame to it. With ``size``, a
    ``(width, height)`` in pixels, the canvas is that big and the frames sit in
    its middle, keeping their top left corner in common.
    """
    width, height = extent(images)
    offset = (0, 0)
    if size is not None:
        if width > size[0] or height > size[1]:
            raise ValueError(f"the animation is {width}x{height} pixels, "
                             f"larger than {size[0]}x{size[1]}")
        offset = ((size[0] - width) // 2, (size[1] - height) // 2)
        width, height = size
    canvas = []
    for im in images:
        page = Image.new("RGB", (width, height), "white")
        page.paste(im.convert("RGB"), offset)
        canvas.append(page)
    return canvas


def pictures(frames, renderer, size=None):
    """An image of each frame, all of them the same size. See :func:`pad`."""
    return pad(rendered(frames, renderer), size)


def encode(canvas, fps=6):
    """The images as the bytes of a looping GIF."""
    out = io.BytesIO()
    canvas[0].save(out, format="GIF", save_all=True,
                   append_images=canvas[1:], duration=int(1000 / fps), loop=0)
    return out.getvalue()


def gif_bytes(frames, renderer, fps=6, limit=MAX_GIF_FRAMES, size=None):
    """Return ``(gif_bytes, frame_count)``. ``size`` is as in :func:`pad`."""
    if not frames:
        raise ValueError("no frames to animate")
    picked = thin(frames, limit)
    return encode(pictures(picked, renderer, size), fps), len(picked)
