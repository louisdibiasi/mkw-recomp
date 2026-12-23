"""The site's pages as HTML. Every visible sentence comes from i18n/<lang>.json; data comes from sources.py."""

from __future__ import annotations

import json
import re
from html import escape, unescape

import home as landing
import mods
import seo
import wiki
from chrome import DISCORD, footer, header
from icons import icon
from sources import REPO, WIKI

FILES = {"home": "index.html", "how": "how-it-works.html", "log": "changelog.html", "changelog": "changelog.html"}
SHOTS_VERSION = "0.1.27"   # the release the screenshots in shots/ were taken from
SHOTS = ["main", "screen", "graphics", "controls", "sound"]
# (asset name suffix, string key); the longer suffixes first, so that "-noavx2" does not match the normal package
PACKAGES = [
    ("windows-x64.zip", "dl.win"),
    ("windows-x64-noavx2.zip", "dl.win_noavx2"),
    ("x86_64.AppImage", "dl.linux"),
    ("x86_64-noavx2.AppImage", "dl.linux_noavx2"),
    ("aarch64.AppImage", "dl.arm"),
]


def href(page: str) -> str:
    return FILES.get(page, page + ".html")


def data_script(ident: str, value) -> str:
    return f'<script type="application/json" id="{ident}">{json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")}</script>'


class Site:
    def __init__(self, lang: str, strings: dict, english: dict, languages: dict, data: dict, url: str, base: str,
                 verify: str = ""):
        self.lang, self.strings, self.english, self.languages = lang, strings, english, languages
        self.data, self.url, self.base, self.verify = data, url, base, verify
        self.root = "" if lang == "en" else "../"

    def t(self, key: str, **values) -> str:
        text = self.strings.get(key) or self.english[key]
        for name, value in values.items():
            text = text.replace("{" + name + "}", str(value))
        return escape(text)

    @property
    def version(self) -> str:
        return self.data["release"]["tag_name"].removeprefix("v")

    @property
    def released(self) -> str:
        return self.data["release"]["published_at"][:10]

    def asset(self, suffix: str) -> dict | None:
        name = f"mkw-recomp-{self.version}-{suffix}"
        return next((a for a in self.data["release"]["assets"] if a["name"] == name), None)

    def released_line(self, key: str) -> str:
        template = self.strings.get(key) or self.english[key]
        date = f'<time data-released datetime="{self.released}">{self.released}</time>'
        return escape(template).replace("{v}", f'<span data-version>{escape(self.version)}</span>').replace("{d}", date)

    # ---- the frame of every page

    def page(self, name: str, body: str, title: str = "", scripts: tuple[str, ...] = (),
             styles: tuple[str, ...] = (), file: str = "", description: str = "") -> str:
        root, local = self.root, ""
        if name == "404":
            root = local = self.base
        elif name == "wiki":   # one English copy, in a folder of its own
            root = local = "../"
        # a page with a lead sentence is described by it, so that no two search results read the same
        lead = re.search(r'<p class="lead">(.*?)</p>', body, re.S)
        if not description and lead and name not in ("home", "wiki"):
            description = escape(unescape(re.sub(r"<[^>]+>", "", lead[1])).strip())
        description = description or self.t("meta.description")
        title = f"{title} | mkw-recomp" if title else self.t("meta.title")
        rtl = ' dir="rtl"' if self.lang == "ar" else ""
        here = "" if name in ("home", "404") else href(name)
        alternates = "" if name in ("404", "wiki") else "".join(
            f'<link rel="alternate" hreflang="{code}" href="{self.url}{"" if code == "en" else code + "/"}{here}">'
            for code in self.languages
        )
        found = ""
        if name != "404":
            folder = "wiki/" if name == "wiki" else "" if self.lang == "en" else self.lang + "/"
            found = seo.head(url=self.url, path=folder + (file or href(name)), lang=self.lang, title=title,
                             description=description, image=self.url + "assets/share.png")
        if self.verify and name == "home" and self.lang == "en":
            found += f'\n<meta name="google-site-verification" content="{escape(self.verify)}">'
        sheets = "".join(f'<link rel="stylesheet" href="{root}assets/{s}">' for s in ("site.css", *styles))
        extra = "".join(f'<script src="{root}assets/{s}" defer></script>' for s in ("site.js", *scripts))
        return f"""<!doctype html>
<html lang="{self.lang}"{rtl} class="no-js">
<head>
<meta charset="utf-8">
<script>document.documentElement.classList.remove("no-js")</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#0b0e14">
<meta name="color-scheme" content="dark">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
{found}
<link rel="icon" href="{root}assets/logo.svg" type="image/svg+xml">
{sheets}
{alternates}
{extra}
</head>
<body id="top">
<a class="skip" href="#main">{self.t("nav.skip")}</a>
{header(self, name, root, local)}
<main id="main">
{body}
</main>
{footer(self, name, root, local)}
</body>
</html>
"""

    def head(self, title: str, lead: str) -> str:
        return f'<div class="pagehead"><h1>{title}</h1><p class="lead">{lead}</p></div>'

    def english_note(self, key: str) -> str:
        return "" if self.lang == "en" else f'<p class="note">{self.t(key)}</p>'

    def known_problems(self) -> str:
        return "<ul class=\"ticks\">" + "".join(f"<li>{self.t(f'status.p{i}')}</li>" for i in range(1, 7)) + "</ul>"

    # ---- pages

    def shot(self, name: str, lazy: bool = True) -> str:
        alt = self.t("tour.alt", name=self.strings.get("tour." + name) or self.english["tour." + name])
        extra = ' loading="lazy"' if lazy else ""
        return (f'<img class="shot" src="{self.root}shots/{self.lang}-{name}.webp" width="1280" height="720" '
                f'alt="{alt}"{extra}>')

    def home(self) -> str:
        packages = {}
        for suffix, _ in PACKAGES:
            a = self.asset(suffix)
            if a:
                packages[suffix] = {"url": a["browser_download_url"], "size": a["size"]}
        labels = {k: self.strings.get(f"hero.download_{k}") or self.english[f"hero.download_{k}"]
                  for k in ("windows", "linux", "arm")}
        body = "\n".join((
            landing.hero(self, packages),
            data_script("packages", {"files": packages, "labels": labels}),
            landing.launcher(self, SHOTS, SHOTS_VERSION),
            landing.perks(self),
            landing.speed(self),
            landing.needs(self),
            landing.questions(self),
            landing.community(self, DISCORD),
        ))
        return self.page("home", body, scripts=("home.js",), styles=("home.css",))

    def download(self) -> str:
        rows = []
        for suffix, key in PACKAGES:
            a = self.asset(suffix)
            if not a:
                continue
            digest = (a.get("digest") or "").removeprefix("sha256:")
            sha = (f'<div class="sha"><code>{digest}</code><button type="button" data-copy="{digest}" '
                   f'data-done="{self.t("dl.copied")}">{self.t("dl.copy")}</button></div>') if digest else ""
            rows.append(f"""<li data-suffix="{suffix}">
  <div class="what"><h2>{icon("windows" if suffix.endswith(".zip") else "linux")} {self.t(key)}</h2><p class="file">{escape(a["name"])}</p>{sha}</div>
  <p class="size">{round(a["size"] / 1048576)} MB</p>
  <a class="btn small" href="{escape(a["browser_download_url"])}">{self.t("dl.get")}</a>
</li>""")
        req = "".join(
            f'<div><dt>{self.t(f"dl.req.{k}")}</dt><dd>{self.t(f"dl.req.{k}.v")}</dd></div>'
            for k in ("os", "cpu", "gpu", "ram", "disk", "game")
        )
        body = f"""{self.head(self.t("dl.title"), self.released_line("dl.lead"))}
<section class="band"><ul class="packages">{"".join(rows)}</ul>
  <p><a href="{REPO}/releases">{self.t("dl.older")}</a></p></section>
<section class="band split">
  <div class="intro"><h2>{self.t("dl.req.title")}</h2></div>
  <dl class="spec">{req}</dl>
</section>
<section class="band thirds">
  <div><h2>{self.t("dl.run.title")}</h2><p>{self.t("dl.run.win")}</p><p>{self.t("dl.run.linux")}</p>
    <pre dir="ltr"><code>chmod +x mkw-recomp-*.AppImage
./mkw-recomp-*.AppImage</code></pre></div>
  <div><h2>{self.t("dl.avx.title")}</h2><p>{self.t("dl.avx.body")}</p></div>
  <div><h2>{self.t("dl.verify.title")}</h2><p>{self.t("dl.verify.body")}</p>
    <pre dir="ltr"><code># Windows (PowerShell)
Get-FileHash .\\mkw-recomp-*.zip
# Linux
sha256sum mkw-recomp-*.AppImage</code></pre></div>
</section>
"""
        return self.page("download", body, self.t("dl.title"))

    def performance(self) -> str:
        runs = self.data["runs"]
        options = lambda values: "".join(f'<option value="{escape(str(v))}">{escape(str(v))}</option>' for v in values)
        systems = "".join(
            f'<option value="{o}">{self.t("perf.os." + o)}</option>' for o in ("windows", "linux", "steamdeck")
        )
        heads = "".join(
            f'<th scope="col">{self.t(k)}</th>'
            for k in ("perf.gpu", "perf.os", "perf.res", "perf.version", "perf.speed", "perf.avg", "perf.low", "perf.cpu")
        )
        body = f"""{self.head(self.t("perf.title"), self.t("perf.lead"))}
<section class="band">
  <div class="intro"><h2>{self.t("perf.chart.title")}</h2><p>{self.t("perf.chart.note", a=self.data["releases"][0], b=self.data["releases"][1])}</p></div>
  <div class="controls">
    <label>{self.t("perf.filter")}<input type="search" id="card-filter" autocomplete="off"></label>
    <label>{self.t("perf.sort")}<select id="card-sort">
      <option value="fps">{self.t("perf.sort.fps")}</option><option value="low">{self.t("perf.sort.low")}</option>
      <option value="logs">{self.t("perf.sort.logs")}</option><option value="name">{self.t("perf.sort.name")}</option>
    </select></label>
    <button type="button" id="card-view" aria-pressed="false" data-table="{self.t("perf.table")}" data-chart="{self.t("perf.chart")}">{self.t("perf.table")}</button>
  </div>
  <p class="legend"><span class="key-avg"></span>{self.t("perf.avg")}<span class="key-low"></span>{self.t("perf.low")}</p>
  <noscript><p><a href="{REPO}/blob/main/docs/project/performance.md">{self.t("run.all")}</a></p></noscript>
  <div id="chart" dir="ltr" data-avg="{self.t("perf.avg")}" data-low="{self.t("perf.low")}" data-logs="{self.t("perf.sort.logs")}" data-speed="{self.t("perf.speed")}"></div>
  <div id="card-table" class="scroll" tabindex="0" hidden></div>
</section>
<section class="band">
  <div class="intro"><h2>{self.t("perf.runs.title")}</h2><p>{self.t("perf.runs.lead")}</p></div>
  <div class="controls">
    <label>{self.t("perf.gpu")}<select id="f-gpu"><option value="">{self.t("perf.any")}</option>{options(sorted({r["gpu"] for r in runs}))}</select></label>
    <label>{self.t("perf.os")}<select id="f-os"><option value="">{self.t("perf.any")}</option>{systems}</select></label>
    <label>{self.t("perf.res")}<select id="f-lines"><option value="">{self.t("perf.any")}</option>{options(sorted({r["lines"] for r in runs if r["lines"]}))}</select></label>
  </div>
  <p id="run-count" aria-live="polite" data-template="{self.t("perf.count")}" data-none="{self.t("perf.none")}"></p>
  <div class="scroll tall" tabindex="0"><table id="runs"><thead><tr>{heads}</tr></thead><tbody></tbody></table></div>
  <p><a href="{REPO}/issues/new?template=performance.yml">{self.t("perf.add")}</a></p>
</section>
{data_script("cards", self.data["cards"])}
{data_script("run-data", runs)}
"""
        return self.page("performance", body, self.t("perf.title"), ("perf.js",))

    def help(self) -> str:
        def block(title: str, groups: list[dict]) -> str:
            out = []
            for g in groups:
                if not g["entries"]:
                    continue
                items = "".join(
                    f'<details id="{e["id"]}"><summary>{e["title"]}</summary><div class="prose">{e["html"]}</div></details>'
                    for e in g["entries"]
                )
                out.append(f'<div class="group"><h3>{escape(g["title"])}</h3>{items}</div>')
            if not out:
                return ""
            return f'<section class="band split" lang="en" dir="ltr"><div class="intro"><h2>{title}</h2></div><div>{"".join(out)}</div></section>'

        faq = block(self.t("help.faq"), self.data["faq"])
        trouble = block(self.t("help.trouble"), self.data["trouble"])
        search = (f'<div class="band search"><label for="q">{self.t("help.search")}</label>'
                  f'<input type="search" id="q" autocomplete="off"><p id="q-none" hidden aria-live="polite">{self.t("help.none")}</p></div>')
        content = (search + self.english_note("help.english") + faq + trouble) if faq or trouble else ""
        body = f"""{self.head(self.t("help.title"), self.t("help.lead"))}
{content}
<section class="band"><p><a href="{WIKI}">{self.t("help.wiki")}</a>, <a href="{WIKI}/Installation">{self.t("steps.guide")}</a>, <a href="{DISCORD}">Discord</a></p></section>
"""
        return self.page("help", body, self.t("help.title"))

    def issues(self) -> str:
        attrs = " ".join(
            f'data-{k}="{self.t("issues." + k)}"' for k in ("loading", "failed", "empty", "comments", "opened")
        )
        body = f"""{self.head(self.t("issues.title"), self.t("issues.lead"))}
<section class="band split">
  <div class="intro"><h2>{self.t("issues.known")}</h2></div>
  <div>{self.known_problems()}</div>
</section>
<section class="band split">
  <div class="intro"><h2>{self.t("issues.open")}</h2>
    <p><a href="{REPO}/issues">{self.t("issues.all")}</a></p></div>
  <div>
    <label class="wide">{self.t("issues.search")}<input type="search" id="issue-q" autocomplete="off"></label>
    <noscript><p>{self.t("issues.failed")}</p></noscript>
    <p id="issue-state" role="status" {attrs}>{self.t("issues.loading")}</p>
    <ul id="issue-list" class="issues" dir="ltr"></ul>
  </div>
</section>
<section class="band split">
  <div class="intro"><h2>{self.t("issues.report.title")}</h2></div>
  <div><p>{self.t("issues.report.body")}</p>
    <p class="actions"><a class="btn small" href="{REPO}/issues/new/choose">{self.t("issues.report.bug")}</a>
    <a class="quiet" href="{REPO}/discussions/categories/q-a">{self.t("issues.report.ask")}</a></p></div>
</section>
"""
        return self.page("issues", body, self.t("issues.title"), ("issues.js",))

    def mods(self) -> str:
        kinds = "".join(
            f'<div><dt>{self.t(f"mods.kinds.{k}")}</dt><dd>{self.t(f"mods.kinds.{k}.v")}</dd></div>'
            for k in ("files", "code", "plugin", "theme")
        )
        body = f"""{self.head(self.t("mods.title"), self.t("mods.lead"))}
<section class="band split">
  <div class="intro"><h2>{self.t("mods.get.title")}</h2></div>
  <div><p>{self.t("mods.get.body")}</p><aside class="warn"><p>{self.t("mods.warn")}</p></aside>
    <p><a href="https://gamebanana.com/games/22152">{self.t("mods.browse")}</a></p></div>
</section>
<section class="band split">
  <div class="intro"><h2>{self.t("mods.kinds.title")}</h2></div>
  <div><dl class="spec">{kinds}</dl>
    <p><a href="{WIKI}/Writing-a-plugin">{self.t("mods.write")}</a>, <a href="{REPO}/tree/main/docs/themes">{self.t("mods.theme_guide")}</a></p></div>
</section>
{mods.section(self.data["mods"], self.t)}
"""
        return self.page("mods", body, self.t("mods.title"), ("mods.js",), ("extra.css",))

    def changelog(self) -> str:
        entries = self.data["changelog"]
        jump = "".join(f'<a href="#v{e["version"].replace(".", "-")}">{escape(e["version"])}</a>' for e in entries)
        items = "".join(
            f'<details id="v{e["version"].replace(".", "-")}"{" open" if i == 0 else ""}><summary>{escape(e["version"])}</summary>'
            f'<div class="prose">{e["html"]}</div></details>'
            for i, e in enumerate(entries)
        )
        body = f"""{self.head(self.t("log.title"), self.t("log.lead"))}
{self.english_note("log.english")}
<section class="band split">
  <nav class="intro jump" aria-label="{self.t("log.jump")}" dir="ltr">{jump}</nav>
  <div class="log" lang="en" dir="ltr">{items}</div>
</section>
"""
        return self.page("changelog", body, self.t("log.title"))

    def roadmap(self) -> str:
        road = self.data["roadmap"]
        sections = "".join(
            f'<li><h2>{escape(s["title"])}</h2><ul>{"".join(f"<li>{i}</li>" for i in s["items"])}</ul></li>'
            for s in road["sections"]
        )
        body = f"""{self.head(self.t("road.title"), self.t("road.lead", d=f"\u2066{road['updated']}\u2069"))}
{self.english_note("road.english")}
<section class="band"><ol class="road" lang="en" dir="ltr">{sections}</ol></section>
"""
        return self.page("roadmap", body, self.t("road.title"))

    def how(self) -> str:
        flow = "".join(
            f'<li><p class="from">{self.t(f"how.{k}")}</p><span class="pipe" aria-hidden="true"></span><p class="to">{self.t(f"how.{k}.out")}</p></li>'
            for k in ("code", "gfx", "shader", "sdk", "assets")
        )
        body = f"""{self.head(self.t("how.title"), self.t("how.lead"))}
<section class="band">
  <div class="flowhead"><h2>{self.t("how.in")}</h2><h2>{self.t("how.out")}</h2></div>
  <ul class="flow">{flow}</ul>
</section>
<section class="band thirds">
  <div><h2>{self.t("how.emu.title")}</h2><p>{self.t("how.emu.body")}</p></div>
  <div><h2>{self.t("how.ai.title")}</h2><p>{self.t("how.ai.body")}</p>
    <p><a href="{REPO}/blob/main/ARCHITECTURE.md">{self.t("how.deeper")}</a></p></div>
</section>
"""
        return self.page("how", body, self.t("how.title"))

    def contribute(self) -> str:
        rules = "".join(f"<li>{self.t(f'con.rules.{i}')}</li>" for i in range(1, 5))
        body = f"""{self.head(self.t("con.title"), self.t("con.lead"))}
<section class="band thirds">
  <div><h2>{self.t("con.code.title")}</h2><p>{self.t("con.code.body")}</p>
    <p><a href="{REPO}/contribute">{self.t("con.first")}</a></p>
    <p><a href="{REPO}/blob/main/tools/build/README.md">{self.t("con.build")}</a></p></div>
  <div><h2>{self.t("con.translate.title")}</h2><p>{self.t("con.translate.body")}</p>
    <p><a href="{REPO}/tree/main/i18n">i18n</a></p></div>
  <div><h2>{self.t("con.perf.title")}</h2><p>{self.t("con.perf.body")}</p>
    <p><a href="{REPO}/issues/new?template=performance.yml">{self.t("perf.add")}</a></p></div>
</section>
<section class="band split">
  <div class="intro"><h2>{self.t("con.rules.title")}</h2><p><a href="{REPO}/blob/main/CONTRIBUTING.md">{self.t("con.guide")}</a></p></div>
  <ul class="ticks">{rules}</ul>
</section>
"""
        return self.page("contribute", body, self.t("con.title"))

    def wiki_page(self, page: dict, all_pages: list[dict]) -> str:
        title = self.t("wiki.title") if page["slug"] == "home" else escape(page["title"])
        start = " ".join(page["text"].split())
        start = start if len(start) <= 155 else start[:155].rsplit(" ", 1)[0]
        description = escape(start) or self.t("wiki.lead")
        return self.page("wiki", wiki.body(page, all_pages, self.t), title, ("wiki.js",), ("extra.css",),
                         wiki.filename(page["slug"]), description)

    def not_found(self) -> str:
        body = f"""{self.head(self.t("nf.title"), self.t("nf.body"))}
<section class="band"><p><a class="btn small" href="{self.base}index.html">{self.t("nf.back")}</a></p></section>
"""
        return self.page("404", body, self.t("nf.title"))
