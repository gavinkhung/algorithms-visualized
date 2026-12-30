"""Links inside the book, which mystmd does not check."""

import re
from pathlib import Path

from algoviz import chapters

ROOT = Path(__file__).resolve().parent.parent


def test_links_between_pages_exist():
    for page in (ROOT / "book").glob("*.md"):
        text = page.read_text()
        for name in re.findall(r"\./([\w-]+\.md)", text):
            assert (ROOT / "book" / name).is_file(), f"{page.name} -> {name}"
        for name in re.findall(r"/embed/([\w-]+)\.html", text):
            assert name in chapters.names(), f"{page.name} -> {name}"


def test_home_page_cards_use_the_names_in_the_menus():
    import importlib.util

    path = ROOT / "utils" / "make_gifs.py"
    spec = importlib.util.spec_from_file_location("make_gifs", path)
    make_gifs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_gifs)
    names = {f"{chapter}_{make_gifs.slug(name)}": name
             for chapter in chapters.names()
             for name in chapters.load(chapter).algorithms}

    text = (ROOT / "book" / "index.md").read_text()
    cards = re.findall(r":header: \*\*(.+?)\*\*\n\n!\[.*?\]\(\./gifs/(\w+)\.gif\)", text)
    assert len(cards) == text.count("./gifs/")
    for header, gif in cards:
        assert names.get(gif) == header, gif


def test_home_page_cards_open_their_own_algorithm():
    from algoviz import ui

    pages = {re.search(r"/embed/([\w-]+)\.html", page.read_text())[1]: page.stem
             for page in (ROOT / "book").glob("*.md") if "/embed/" in page.read_text()}
    text = (ROOT / "book" / "index.md").read_text()
    links = re.findall(r":link: (\S+)\n:header: \*\*(.+?)\*\*", text)
    known = {(f"/{pages[chapter].replace('_', '-')}/?algorithm={ui.slug(name)}", name)
             for chapter in pages for name in chapters.load(chapter).algorithms}
    assert links and set(links) <= known
