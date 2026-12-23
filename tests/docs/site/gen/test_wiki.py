"""docs/site/gen/wiki.py: the wiki as pages of the site, without anything on game files, links and anchors intact."""

from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "docs/site/gen"))

import sources  # noqa: E402
import wiki  # noqa: E402

FILES = {
    "Home.md": (
        "Start with [the answers](FAQ) or [setup](Installation).\n\n"
        "## Where\n\n[Play over LAN](LAN-play#two-pcs), [plugins](Writing-a-plugin), [zadig](https://zadig.akeo.ie/).\n"
    ),
    "FAQ.md": (
        "## The game\n\n### Is <b>it</b> safe?\n\n<script>alert(1)</script> See [below](#main), #12.\n\n"
        "### Where from?\n\nDump your cartridge.\n\n#### A step\n\nThen press the button.\n\n"
        "### Entities\n\nHow to d&#117;mp it.\n\n"
        "### Emphasis\n\nHow to d*ump* it.\n\n"
        "## Main\n\nSee [again](#is-bitb-safe) and [LAN](LAN-play#two-pcs) and [gone](#where-from) "
        "and [setup](Installation#first).\n"
    ),
    "Installation.md": "## First setup\n\nChoose your dump.\n\n## Requirements\n\n",
    "LAN-play.md": "## Two PCs\n\nSame network. [Back](Home).\n\n## Two PCs\n\nAgain.\n\n## Empty\n",
    "_Sidebar.md": "[Home](Home)\n",
    "Secret.md": "## Not listed\n\nText.\n",
}


def t(key: str, **values) -> str:
    return escape(" ".join([key, *map(str, values.values())]))


@pytest.fixture
def pages(tmp_path):
    for name, text in FILES.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return wiki.pages(tmp_path)


def ids(html: str) -> list[str]:
    return re.findall(r'\sid="([^"]*)"', html)


def test_only_listed_pages_with_something_left_are_published(pages):
    assert [p["slug"] for p in pages] == ["home", "lan-play", "faq"]
    assert set(pages[0]) == {"slug", "title", "html", "headings", "partial", "text"}


def test_nothing_on_game_files_is_published(pages):
    everything = "".join(p["html"] + p["text"] + str(p["headings"]) for p in pages)
    assert not sources.GAME_FILES.search(everything)
    for gone in ("cartridge", "A step", "Entities", "Emphasis"):
        assert gone not in everything
    assert "Is &lt;b&gt;it&lt;/b&gt; safe?" in everything


def test_wiki_text_stays_inert_and_hosts_stay_limited(pages):
    home, faq = pages[0]["html"], pages[2]["html"]
    assert "<script>" not in faq and "&lt;script&gt;" in faq
    assert "zadig.</p>" in home and "zadig.akeo.ie" not in home


def test_links_between_pages_are_local_and_dropped_ones_go_to_github(pages):
    home, lan, faq = (p["html"] for p in pages)
    assert 'href="faq.html"' in home and 'href="lan-play.html#two-pcs"' in home
    assert f'href="{sources.WIKI}/Installation"' in home
    assert f'href="{sources.WIKI}/Writing-a-plugin"' in home
    assert 'href="index.html"' in lan
    assert 'href="#is-bitb-safe"' in faq
    assert f'href="{sources.WIKI}/FAQ#where-from"' in faq
    assert f'href="{sources.WIKI}/Installation#first"' in faq
    assert f'href="{sources.REPO}/issues/12"' in faq


def test_heading_ids_are_unique_and_in_page_anchors_follow_them(pages):
    lan, faq = pages[1], pages[2]
    assert [i for i, _ in lan["headings"]] == ["two-pcs", "two-pcs-1"]
    assert [title for _, title in lan["headings"]] == ["Two PCs", "Two PCs"]
    assert "main" not in ids(faq["html"]), "the page frame already has id=main"
    renamed = dict((title, ident) for ident, title in faq["headings"])["Main"]
    assert f'href="#{renamed}"' in faq["html"]
    for page in pages:
        found = ids(page["html"])
        assert len(found) == len(set(found))
        assert set(re.findall(r'href="#([^"]+)"', page["html"])) <= set(found)


def test_a_page_with_a_section_left_out_says_where_the_rest_is(pages):
    faq, lan = pages[2], pages[1]
    assert faq["partial"] and not lan["partial"]
    assert f'href="{sources.WIKI}/FAQ">wiki.partial</a>' in wiki.body(faq, pages, t)
    assert "wiki.partial" not in wiki.body(lan, pages, t)


def test_no_wiki_gives_no_pages(tmp_path):
    assert wiki.pages(None) == []
    assert wiki.pages(tmp_path / "missing") == []
    (tmp_path / "Installation.md").write_text("## Setup\n\nDump it.\n", encoding="utf-8")
    assert wiki.pages(tmp_path) == []


def test_the_body_has_the_sidebar_the_article_and_the_edit_link(pages):
    html = wiki.body(pages[2], pages, t)
    assert '<article class="wiki-article prose" lang="en" dir="ltr">' in html
    assert f'href="{sources.WIKI}/FAQ/_edit"' in html
    assert 'href="lan-play.html"' in html and 'href="faq.html" aria-current="page"' in html
    assert 'type="search"' in html and 'href="#the-game"' in html
    assert "wiki.toc" in html and "data-words=" in html
    assert len(ids(html)) == len(set(ids(html)))


def test_the_home_body_is_the_index_of_the_wiki(pages):
    html = wiki.body(pages[0], pages, t)
    assert "wiki.title" in html and 'class="wiki-cards"' in html
    assert 'href="faq.html"' in html and f'href="{sources.WIKI}/Home/_edit"' in html
    assert wiki.filename("home") == "index.html" and wiki.filename("faq") == "faq.html"


def test_the_projects_own_wiki_says_nothing_on_game_files():
    clone = ROOT / "build/wiki"
    if not clone.is_dir():
        pytest.skip("no wiki clone")
    found = wiki.pages(clone)
    assert found and found[0]["slug"] == "home"
    for page in found:
        assert not sources.GAME_FILES.search(wiki.body(page, found, t)), page["slug"]


SECRET = "## The game\n\n### Secret\n\nfrom-outside-the-wiki\n"


def published(folder: Path) -> str:
    entries = [e["html"] for g in sources.wiki_entries(folder, "FAQ") for e in g["entries"]]
    return "".join(entries + [p["html"] for p in wiki.pages(folder)])


def test_a_wiki_file_that_is_a_link_is_not_read(tmp_path, monkeypatch):
    # anyone who can edit the wiki can commit a symlink, and the workflow's clone would follow it
    (tmp_path / "FAQ.md").write_text(SECRET, encoding="utf-8")
    assert "from-outside-the-wiki" in published(tmp_path)
    monkeypatch.setattr(Path, "is_symlink", lambda self: self.name == "FAQ.md")
    assert "from-outside-the-wiki" not in published(tmp_path)


def test_a_real_link_out_of_the_wiki_is_not_read(tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text(SECRET, encoding="utf-8")
    folder = tmp_path / "wiki"
    folder.mkdir()
    try:
        (folder / "FAQ.md").symlink_to(outside)
    except OSError:
        pytest.skip("this system does not let the test make a symlink")
    assert "from-outside-the-wiki" not in published(folder)


def test_an_index_card_names_at_most_three_topics():
    headings = [(f"h{i}", f"Topic {i}") for i in range(6)]
    page = {"slug": "faq", "title": "FAQ", "headings": headings, "text": "", "html": ""}
    card = wiki._card(page)
    assert card.count('href="faq.html#') == 3 and "Topic 3" not in card.split("<ul>")[1]


def test_the_index_does_not_list_the_pages_twice_and_an_article_has_an_acrylic_sidebar(pages):
    home, faq = wiki.body(pages[0], pages, t), wiki.body(pages[2], pages, t)
    assert 'class="wiki-pages"' not in home and 'id="wiki-q"' in home
    assert 'class="wiki-side glass"' in faq and 'class="wiki-pages"' in faq
