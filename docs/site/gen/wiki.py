"""The project's wiki as pages of the site.

Why: the guides are written and kept in the GitHub wiki; the site shows them where a search finds them, without
anything on getting or preparing game files (sources.GAME_FILES: such a section is left out, the wiki keeps it).
Run through generate.py; pages() reads a wiki clone, body() lays one page out.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from html import escape, unescape
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt

import sources

# (file in the wiki, title), in the order of the wiki's sidebar; no other file is published
ALLOWED = [
    ("Home", "Home"), ("Installation", "Installation"), ("Settings-and-mkw.ini", "Settings and mkw.ini"),
    ("Controls", "Controls"), ("Racing-wheels", "Racing wheels"), ("LAN-play", "LAN play"),
    ("Steam-Deck", "Steam Deck"), ("Mods", "Mods"), ("Writing-a-plugin", "Writing a plugin"),
    ("Troubleshooting", "Troubleshooting"), ("FAQ", "FAQ"), ("Reporting-a-bug", "Reporting a bug"),
]  # fmt: skip
STEMS = {sources.slug(stem): stem for stem, _ in ALLOWED}
RESERVED_IDS = {"main", "nav", "wiki-q"}   # already on the page around the article
CARD_HEADINGS = 3
HEADING = re.compile(r"<h([1-6])>(.*?)</h\1>", re.S)
LINK = re.compile(rf'href="{re.escape(sources.WIKI)}/([^"#?/]+)(#[^"]*)?"')

_md = MarkdownIt("commonmark", {"html": False}).enable("table")


def filename(page_slug: str) -> str:
    return "index.html" if page_slug == "home" else f"{page_slug}.html"


def _plain(html: str) -> str:
    return unescape(re.sub(r"<[^>]+>", "", html)).strip()


def _split(text: str) -> tuple[str, list[tuple[int, str, str]]]:
    """The text before the first heading, then (level, heading, body) of every section."""
    lines = text.split("\n")
    marks = [(int(tok.tag[1]), *tok.map) for tok in _md.parse(text) if tok.type == "heading_open" and tok.level == 0]
    ends = [start for _, start, _ in marks[1:]] + [len(lines)]
    preamble = "\n".join(lines[: marks[0][1] if marks else len(lines)])
    return preamble, [
        (level, "\n".join(lines[start:after]), "\n".join(lines[after:end]))
        for (level, start, after), end in zip(marks, ends)
    ]


def _speaks_of_game_files(source: str, stem: str) -> bool:
    # as written, and as read: an entity or emphasis inside a word must not hide it
    return bool(
        sources.GAME_FILES.search(source)
        or sources.GAME_FILES.search(_plain(sources.render(source, sources.WIKI, stem)))
    )


def _publishable(text: str, stem: str) -> str:
    """The page's Markdown without the sections on game files (with their subsections); "" when nothing is left."""
    preamble, sections = _split(text.replace("\r\n", "\n").replace("\r", "\n"))
    if _speaks_of_game_files(preamble, stem):
        preamble = ""
    kept: list[tuple[int, str, str]] = []
    dropped_level = 0
    for level, heading, body in sections:
        if dropped_level and level > dropped_level:
            continue
        dropped_level = level if _speaks_of_game_files(f"{heading}\n{body}", stem) else 0
        if not dropped_level:
            kept.append((level, heading, body))
    # from the end, so that a heading stays only for its own text or a subsection that stays
    useful: list[tuple[int, str, str]] = []
    for level, heading, body in reversed(kept):
        if body.strip() or (useful and useful[0][0] > level):
            useful.insert(0, (level, heading, body))
    if not useful and not preamble.strip():
        return ""
    return "\n\n".join([preamble, *(f"{heading}\n{body}" for _, heading, body in useful)])


def _number_headings(html: str) -> tuple[str, list[tuple[str, str]], dict[str, str]]:
    """Ids for the headings: html, [(id, title)], and {GitHub's anchor: id} for the links written for the wiki."""
    headings: list[tuple[str, str]] = []
    anchors: dict[str, str] = {}
    used = set(RESERVED_IDS)
    seen: dict[str, int] = {}

    def number(match: re.Match[str]) -> str:
        title = _plain(match[2])
        base = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") or "section"
        count = seen.get(base, 0)
        seen[base] = count + 1
        anchor = f"{base}-{count}" if count else base
        ident = anchor
        while ident in used:
            ident += "-x"
        used.add(ident)
        anchors.setdefault(anchor, ident)
        headings.append((ident, title))
        level = max(2, int(match[1]))   # the page's title is its h1
        return f'<h{level} id="{ident}">{match[2]}</h{level}>'

    return HEADING.sub(number, html), headings, anchors


def _localise(html: str, here: str, anchors_of: dict[str, dict[str, str]]) -> str:
    """Links into the wiki point at the site's own page; what the site does not show stays on GitHub."""

    def local(match: re.Match[str]) -> str:
        target = sources.slug(unquote(match[1]))
        if target not in anchors_of or STEMS[target] != unquote(match[1]):
            return match[0]
        anchor = unquote(match[2][1:]).lower() if match[2] else ""
        if not anchor:
            return f'href="{filename(target)}"'
        if anchor not in anchors_of[target]:
            return match[0]
        page = "" if target == here else filename(target)
        return f'href="{page}#{escape(anchors_of[target][anchor])}"'

    return LINK.sub(local, html)


def pages(wiki_dir: Path | None) -> list[dict]:
    """The publishable pages: {slug, title, html, headings: [(id, title)], text}; "home" first, [] without a wiki."""
    if not wiki_dir or not wiki_dir.is_dir():
        return []
    found, anchors_of = [], {}
    for stem, title in ALLOWED:
        path = sources.wiki_file(wiki_dir, stem)
        if not path:
            continue
        written = path.read_text(encoding="utf-8")
        source = _publishable(written, stem)
        # the home page is the index: it is there even when none of its own text is
        if not source and stem != "Home":
            continue
        html, headings, anchors = _number_headings(sources.render(source, sources.WIKI, stem))
        ident = sources.slug(stem)
        anchors_of[ident] = anchors
        partial = _speaks_of_game_files(written, stem)
        found.append({"slug": ident, "title": title, "html": html, "headings": headings, "partial": partial})
    if not any(p["slug"] != "home" or p["html"].strip() for p in found):
        return []
    if found[0]["slug"] != "home":
        anchors_of["home"] = {}
        found.insert(0, {"slug": "home", "title": "Home", "html": "", "headings": []})
    out = []
    for page in found:
        html = _localise(page["html"], page["slug"], anchors_of)
        out.append(page | {"html": html, "text": _plain(html)})
    return out


def _words(page: dict) -> str:
    """Each word of a page once: what the filter box searches, small enough to sit in every page's sidebar."""
    text = " ".join([page["title"], *(title for _, title in page["headings"]), page["text"]])
    return escape(" ".join(sorted(set(re.findall(r"\w+(?:[.\-]\w+)*", text.lower())))))


def _contents(page: dict) -> str:
    levels = {ident: level for level, ident in re.findall(r'<h([2-6]) id="([^"]*)"', page["html"])}
    return "".join(
        f'<li class="level-{levels.get(ident, "2")}"><a href="#{escape(ident)}">{escape(title)}</a></li>'
        for ident, title in page["headings"]
    )


def _card(page: dict) -> str:
    target = filename(page["slug"])
    topics = "".join(
        f'<li><a href="{target}#{escape(ident)}">{escape(title)}</a></li>'
        for ident, title in page["headings"][:CARD_HEADINGS]
    )
    return (
        f'<li data-words="{_words(page)}"><h2><a href="{target}">{escape(page["title"])}</a></h2>'
        f"<ul>{topics}</ul></li>"
    )


def _sidebar(page: dict, all_pages: list[dict], t: Callable[..., str]) -> str:
    """The page list and, under it, the headings of the page being read."""
    listed = []
    for other in all_pages:
        current = ' aria-current="page"' if other["slug"] == page["slug"] else ""
        listed.append(
            f'<li data-words="{_words(other)}"><a href="{filename(other["slug"])}"{current}>'
            f"{escape(other['title'])}</a></li>"
        )
    contents = _contents(page)
    if contents:
        contents = (
            f'<details class="wiki-menu" open><summary>{t("wiki.toc")}</summary>'
            f'<nav aria-label="{t("wiki.toc")}"><ul class="wiki-toc" lang="en" dir="ltr">{contents}</ul></nav></details>'
        )
    return f"""<details class="wiki-menu" open><summary>{t("wiki.pages")}</summary>
      <nav aria-label="{t("wiki.pages")}"><ul class="wiki-pages" lang="en" dir="ltr">{"".join(listed)}</ul></nav></details>
    {contents}"""


def body(page: dict, all_pages: list[dict], t: Callable[..., str]) -> str:
    """One page's content. The "home" page is the index: a filter over one card a page, with no sidebar."""
    home = page["slug"] == "home"
    heading = t("wiki.title") if home else escape(page["title"])
    lead = t("wiki.lead") if home else f'<a href="{filename("home")}">{t("wiki.title")}</a>'
    cards = ""
    if home:
        cards = f'<ul class="wiki-cards">{"".join(_card(p) for p in all_pages if p["slug"] != "home")}</ul>'
    edit = f"{sources.WIKI}/{STEMS[page['slug']]}/_edit"
    if page.get("partial"):
        whole = f"{sources.WIKI}/{STEMS[page['slug']]}"
        cards += f'<p class="note-i"><a href="{whole}">{t("wiki.partial")}</a></p>'
    find = (
        f'<label>{t("wiki.filter")}<input id="wiki-q" type="search" autocomplete="off"></label>'
    )
    none = f'<p class="hint wiki-none" role="status" hidden>{t("wiki.none")}</p>'
    if home:
        aside = f'<div class="controls wiki-filter glass">{find}</div>\n  {none}'
    else:
        aside = f"""<aside class="wiki-side glass">
    <div class="controls wiki-filter">{find}</div>
    {none}
    {_sidebar(page, all_pages, t)}
  </aside>"""
    return f"""<div class="pagehead wiki-head"><h1>{heading}</h1><p class="lead">{lead}</p></div>
<section class="band wiki{" wiki-index" if home else ""} glow" data-wiki>
  {aside}
  <article class="wiki-article prose" lang="en" dir="ltr">
    {page["html"]}{cards}
    <p class="wiki-edit"><a href="{edit}">{t("wiki.edit")}</a></p>
  </article>
</section>
"""
