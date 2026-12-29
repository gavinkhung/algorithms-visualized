"""The chapters, one file each. See :mod:`algoviz.chapter`."""

from importlib import import_module
from pathlib import Path


def names():
    """Every chapter's file name, in alphabetical order."""
    return sorted(p.stem for p in Path(__file__).parent.glob("*.py")
                  if p.stem != "__init__")


def load(name):
    """The :class:`~algoviz.chapter.Chapter` in the file ``name``."""
    return import_module(f"{__name__}.{name}").CHAPTER
