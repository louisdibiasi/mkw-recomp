"""The bodies of the help, issues, changelog, how it works and contribute pages; assets/inner.css styles them.

Why: these pages hold far more than a reader wants at once. Each shows a little and keeps the rest one click away,
and everything stays readable without JavaScript: assets/inner.js only hides what the reader has not asked for.

Used by pages.py, which frames what these functions return.
"""

from __future__ import annotations

import re
from html import escape, unescape

from chrome import DISCORD
from icons import icon
from sources import REPO, WIKI, slug

HELP_TOPICS = (("faq", "faq", "help.faq"), ("trouble", "troubleshooting", "help.trouble"))
STORY = ("copy", "translate", "compile", "graphics", "play")
NOTES = f"{REPO}/blob/main/"


# ---- help

def _topics(site) -> list[tuple[str, str, list[tuple[str, dict]]]]:
    """(kind's string key, kind, [(id, group)]) for the wiki pages that have something to show."""
    found = []
    for data, page, key in HELP_TOPICS:
        groups = [(f"topic-{slug(page + ' ' + g['title'])}", g) for g in site.data[data] if g["entries"]]
        if groups:
            found.append((key, page, groups))
    return found


def _chips(site, topics) -> str:
    rows = []
    for key, _, groups in topics:
        links = "".join(
            f'<li><a class="topic-chip chip" href="#{ident}" lang="en" dir="ltr">{escape(g["title"])}'
            f'<span>{len(g["entries"])}</span></a></li>'
            for ident, g in groups
        )
        rows.append(f'<div class="topic-row"><p>{site.t(key)}</p><ul class="chips">{links}</ul></div>')
    return f'<nav class="topics" aria-label="{site.t("help.topics")}">{"".join(rows)}</nav>'


def _topic(site, key: str, ident: str, group: dict) -> str:
    items = "".join(
        f'<details id="{e["id"]}"><summary>{e["title"]}</summary><div class="prose">{e["html"]}</div></details>'
        for e in group["entries"]
    )
    return (f'<section class="topic" id="{ident}" aria-labelledby="{ident}-title"><p class="kind">{site.t(key)}</p>'
            f'<h2 id="{ident}-title" lang="en" dir="ltr">{escape(group["title"])}</h2>'
            f'<div lang="en" dir="ltr">{items}</div></section>')


def help_body(site) -> str:
    topics = _topics(site)
    content = ""
    if topics:
        sections = "".join(_topic(site, key, ident, g) for key, _, groups in topics for ident, g in groups)
        content = f"""<div class="band inner glow">
  <div class="glass finder">
    <label for="q">{site.t("help.search")}</label>
    <input type="search" id="q" autocomplete="off">
    <p id="q-count" role="status" data-template="{site.t("help.count")}"></p>
    {_chips(site, topics)}
  </div>
</div>
{site.english_note("help.english")}
<div class="band inner answers"><p id="q-none" hidden aria-live="polite">{site.t("help.none")}</p>{sections}</div>"""
    links = "".join(
        f'<a class="btn ghost small" href="{url}">{label}</a>'
        for url, label in ((WIKI, site.t("help.wiki")), (f"{WIKI}/Installation", site.t("steps.guide")),
                           (DISCORD, "Discord"))
    )
    return f"""{site.head(site.t("help.title"), site.t("help.lead"))}
{content}
<section class="band inner"><p class="actions">{links}</p></section>
"""


# ---- issues

def issues_body(site) -> str:
    attrs = " ".join(
        f'data-{k}="{site.t("issues." + k)}"' for k in ("loading", "failed", "empty", "comments", "opened", "count")
    )
    everything = f'<a class="btn ghost small" href="{REPO}/issues">{site.t("issues.all")}</a>'
    return f"""{site.head(site.t("issues.title"), site.t("issues.lead"))}
<section class="band inner known">
  <h2>{site.t("issues.known")}</h2>
  {site.known_problems()}
</section>
<section class="band inner glow">
  <div class="sectionhead"><h2>{site.t("issues.open")}</h2><a href="{REPO}/issues">{site.t("issues.all")}</a></div>
  <noscript><p>{everything}</p></noscript>
  <div class="issue-app">
    <div id="issue-tools" class="glass issue-tools" hidden>
      <label>{site.t("issues.search")}<input type="search" id="issue-q" autocomplete="off"></label>
      <div id="issue-labels" class="chips" role="group" aria-label="{site.t("issues.labels")}" data-all="{site.t("issues.all_labels")}"></div>
    </div>
    <p id="issue-state" role="status" {attrs}>{site.t("issues.loading")}</p>
    <p id="issue-fallback" hidden>{everything}</p>
    <ul id="issue-list" class="issue-cards"></ul>
    <button type="button" id="issue-more" class="btn ghost small" hidden>{site.t("issues.more")}</button>
  </div>
</section>
<section class="band inner">
  <div class="glass plate"><h2>{site.t("issues.report.title")}</h2><p>{site.t("issues.report.body")}</p>
    <p class="actions"><a class="btn small" href="{REPO}/issues/new/choose">{site.t("issues.report.bug")}</a>
    <a class="quiet" href="{REPO}/discussions/categories/q-a">{site.t("issues.report.ask")}</a></p></div>
</section>
"""


# ---- changelog

def _anchor(version: str) -> str:
    return "v" + version.replace(".", "-")


def _split(html: str) -> tuple[str, str]:
    """A release's notes as (summary paragraph, everything after it)."""
    found = re.match(r"\s*(<p>.*?</p>)\s*(.*)", html, re.S)
    return (found[1], found[2]) if found else ("", html)


def _latest(site, entry: dict) -> str:
    summary, rest = _split(entry["html"])
    date = ""
    if entry["version"] == site.version:   # the date is the release snapshot's: only its own notes may carry it
        stamp = f'<time datetime="{site.released}">{site.released}</time>'
        date = f'<p class="date">{site.t("log.released").replace("{d}", stamp)}</p>'
    return f"""<article class="release glass" id="{_anchor(entry["version"])}">
    <p class="kind">{site.t("log.latest")}</p>
    <h2 dir="ltr">{escape(entry["version"])}</h2>
    {date}
    <div class="summary prose" lang="en" dir="ltr">{summary}</div>
    <details class="notes"><summary>{site.t("log.notes")}{icon("down")}</summary><div class="prose" lang="en" dir="ltr">{rest}</div></details>
    <p class="actions"><a class="btn small" href="download.html">{site.t("nav.download")}</a></p>
  </article>"""


def _older(entry: dict) -> str:
    gist = escape(unescape(re.sub(r"<[^>]+>", "", _split(entry["html"])[0])))
    return (f'<li><details id="{_anchor(entry["version"])}"><summary><b dir="ltr">{escape(entry["version"])}</b>'
            f'<span class="gist" lang="en" dir="ltr">{gist}</span>{icon("down")}</summary>'
            f'<div class="prose" lang="en" dir="ltr">{entry["html"]}</div></details></li>')


def changelog_body(site) -> str:
    entries = site.data["changelog"]
    head = f"""{site.head(site.t("log.title"), site.t("log.lead"))}
{site.english_note("log.english")}"""
    if not entries:
        return head
    jump = "".join(f'<a class="chip" href="#{_anchor(e["version"])}">{escape(e["version"])}</a>' for e in entries)
    return f"""{head}
<section class="band inner glow">
  {_latest(site, entries[0])}
</section>
<section class="band inner">
  <div class="sectionhead"><h2>{site.t("dl.older")}</h2>
    <details class="jump-to"><summary>{site.t("log.jump")}{icon("down")}</summary><nav class="chips" aria-label="{site.t("log.jump")}" dir="ltr">{jump}</nav></details></div>
  <ol class="timeline">{"".join(_older(e) for e in entries[1:])}</ol>
  <button type="button" id="log-more" class="btn ghost small" hidden>{site.t("log.older")}</button>
</section>
"""


# ---- how it works

def _versus(site, name: str, side: str) -> str:
    points = "".join(f"<li>{site.t(f'how.vs.{side}.{i}')}</li>" for i in range(1, 4))
    return f'<div class="glass side {side}"><h3>{name}</h3><ul class="ticks">{points}</ul></div>'


def how_body(site) -> str:
    story = "".join(
        f'<li class="glass"><h3>{site.t(f"how.step.{k}")}</h3><p>{site.t(f"how.step.{k}.v")}</p></li>' for k in STORY
    )
    flow = "".join(
        f'<li><p class="from">{site.t(f"how.{k}")}</p><span class="pipe" aria-hidden="true"></span>'
        f'<p class="to">{site.t(f"how.{k}.out")}</p></li>'
        for k in ("code", "gfx", "shader", "sdk", "assets")
    )
    return f"""{site.head(site.t("how.title"), site.t("how.lead"))}
<section class="band inner glow">
  <h2>{site.t("how.story.title")}</h2>
  <ol class="story">{story}</ol>
  <p class="after">{site.t("how.once")}</p>
</section>
<section class="band inner glow">
  <h2>{site.t("how.vs.title")}</h2>
  <div class="versus">{_versus(site, site.t("how.vs.emu"), "emu")}{_versus(site, "MKW Recomp", "ours")}</div>
  <h3>{site.t("how.emu.title")}</h3><p>{site.t("how.emu.body")}</p>
</section>
<section class="band inner">
  <details class="curious glass"><summary>{site.t("how.curious")}{icon("down")}</summary>
    <div class="flowhead"><h2>{site.t("how.in")}</h2><h2>{site.t("how.out")}</h2></div>
    <ul class="flow">{flow}</ul>
    <p><a href="{NOTES}ARCHITECTURE.md">{site.t("how.deeper")}</a></p>
  </details>
  <h3>{site.t("how.ai.title")}</h3><p>{site.t("how.ai.body")}</p>
</section>
"""


# ---- contribute

def _way(title: str, body: str, links: tuple[tuple[str, str], ...], extra: str = "") -> str:
    anchors = "".join(f'<a href="{url}">{label}</a>' for url, label in links)
    return f'<li class="way glass{extra}"><h3>{title}</h3><p>{body}</p><p class="links">{anchors}</p></li>'


def _ways(site) -> str:
    t = site.t
    return "".join((
        _way(t("con.code.title"), t("con.code.body"), (
            (f"{REPO}/contribute", t("con.first")), ("roadmap.html", t("nav.roadmap")),
            (f"{NOTES}tools/build/README.md", t("con.build")))),
        _way(t("con.translate.title"), f'{t("con.translate.body")} {t("con.translate.how")}', (
            (f"{REPO}/tree/main/i18n", "i18n"),)),
        _way(t("con.perf.title"), t("con.perf.body"), (
            (f"{REPO}/issues/new?template=performance.yml", t("perf.add")),)),
        _way(t("con.bug.title"), t("issues.report.body"), (
            (f"{REPO}/issues/new/choose", t("issues.report.bug")), ("issues.html", t("nav.issues")))),
        _way(t("nav.wiki"), t("con.wiki.body"), ((WIKI, t("help.wiki")),)),
        _way(t("con.discord.title"), t("con.discord.body"), ((DISCORD, t("cta.discord")),)),
        _way(t("con.logic.title"), t("con.logic.body"), (
            (f"{REPO}/tree/main/docs/logic-hz", "docs/logic-hz"),), " across"),
    ))


def contribute_body(site) -> str:
    commands = {2: "git config core.hooksPath tools/git", 4: "ruff check\nuv run tools/docs/check.py"}
    steps = "".join(
        f'<li><h3>{site.t(f"con.pr.{i}")}</h3><p>{site.t(f"con.pr.{i}.v")}</p>'
        + (f'<pre dir="ltr"><code>{commands[i]}</code></pre>' if i in commands else "")
        + "</li>"
        for i in range(1, 6)
    )
    rules = "".join(f"<li>{site.t(f'con.rules.{i}')}</li>" for i in range(1, 6))
    return f"""{site.head(site.t("con.title"), site.t("con.lead"))}
<section class="band inner glow">
  <h2>{site.t("con.ways")}</h2>
  <ul class="ways">{_ways(site)}</ul>
</section>
<section class="band inner">
  <h2>{site.t("con.pr.title")}</h2>
  <ol class="steps">{steps}</ol>
  <p class="actions"><a class="btn small" href="{NOTES}CONTRIBUTING.md">{site.t("con.guide")}</a>
  <a class="quiet" href="{NOTES}AGENTS.md">{site.t("con.agents")}</a></p>
</section>
<section class="band inner glow">
  <div class="glass plate"><h2>{site.t("con.rules.title")}</h2><ul class="ticks">{rules}</ul></div>
</section>
"""
