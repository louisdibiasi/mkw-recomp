"""The site's pages as HTML. Every visible sentence comes from i18n/<lang>.json; data comes from sources.py."""

from __future__ import annotations

import json
from html import escape

from sources import REPO, WIKI

DISCORD = "https://discord.gg/8uYBkjQkEg"
ARCHIVE = "https://archive.org/search?query=subject%3A%22mkw-recomp%22"
NAV = ["download", "performance", "help", "issues", "mods", "how", "changelog"]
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
    def __init__(self, lang: str, strings: dict, english: dict, languages: dict, data: dict, url: str, base: str):
        self.lang, self.strings, self.english, self.languages = lang, strings, english, languages
        self.data, self.url, self.base = data, url, base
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

    def page(self, name: str, body: str, title: str = "", scripts: tuple[str, ...] = ()) -> str:
        root = self.root
        prefix = self.base if name == "404" else ""
        if prefix:
            root = prefix
        title = f"{title} | mkw-recomp" if title else self.t("meta.title")
        rtl = ' dir="rtl"' if self.lang == "ar" else ""
        here = "" if name in ("home", "404") else href(name)
        alternates = "".join(
            f'<link rel="alternate" hreflang="{code}" href="{self.url}{"" if code == "en" else code + "/"}{here}">'
            for code in self.languages
        )
        links = []
        for item in NAV:
            current = ' aria-current="page"' if item == name else ""
            extra_class = ' class="menu-only"' if item == "download" else ""
            key = "nav.changelog" if item == "changelog" else f"nav.{item}"
            links.append(f'<a{extra_class} href="{prefix}{href(item)}"{current}>{self.t(key)}</a>')
        langs = []
        for code, label in self.languages.items():
            if name == "404":
                target = self.base + ("" if code == "en" else code + "/") + "index.html"
            else:
                target = root + ("" if code == "en" else code + "/") + href(name)
            current = ' aria-current="true"' if code == self.lang else ""
            langs.append(f'<a href="{target}" lang="{code}" hreflang="{code}"{current}>{escape(label)}</a>')
        extra = "".join(f'<script src="{root}assets/{s}" defer></script>' for s in ("site.js", *scripts))
        return f"""<!doctype html>
<html lang="{self.lang}"{rtl} class="no-js">
<head>
<meta charset="utf-8">
<script>document.documentElement.classList.remove("no-js")</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{self.t("meta.description")}">
<meta name="theme-color" content="#0b0e14">
<meta name="color-scheme" content="dark">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{self.t("meta.description")}">
<meta property="og:image" content="{self.url}shots/en-main.webp">
<link rel="icon" href="{root}assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/site.css">
{alternates}
{extra}
</head>
<body>
<a class="skip" href="#main">{self.t("nav.skip")}</a>
<header class="top">
  <a class="brand" href="{prefix}index.html"><img src="{root}assets/logo.svg" width="32" height="32" alt="">MKW Recomp</a>
  <button class="burger" type="button" aria-expanded="false" aria-controls="nav">{self.t("nav.menu")}</button>
  <nav id="nav">{"".join(links)}</nav>
  <details class="lang">
    <summary aria-label="{self.t("nav.language")}: {escape(self.languages[self.lang])}">{escape(self.languages[self.lang])}</summary>
    <div>{"".join(langs)}</div>
  </details>
  <a class="gh" href="{REPO}">GitHub</a>
  <a class="btn small cta" href="{prefix}{href("download")}">{self.t("nav.download")}</a>
</header>
<main id="main">
{body}
</main>
<footer>
  <div class="foot">
    <a class="brand" href="{prefix}index.html"><img src="{root}assets/logo.svg" width="32" height="32" alt="">MKW Recomp</a>
  <nav aria-label="{self.t("foot.project")}">
    <a href="{prefix}{href("download")}">{self.t("nav.download")}</a>
    <a href="{prefix}{href("roadmap")}">{self.t("nav.roadmap")}</a>
    <a href="{prefix}{href("how")}">{self.t("nav.how")}</a>
    <a href="{prefix}{href("contribute")}">{self.t("nav.contribute")}</a>
    <a href="{DISCORD}">Discord</a>
    <a href="{REPO}/discussions">Discussions</a>
    <a href="{prefix}{href("issues")}">{self.t("nav.issues")}</a>
    <a href="{WIKI}">{self.t("foot.wiki")}</a>
    <a href="{REPO}">{self.t("foot.source")}</a>
    <a href="{REPO}/releases">{self.t("foot.releases")}</a>
    <a href="{ARCHIVE}">{self.t("foot.archive")}</a>
  </nav>
  </div>
  <p>{self.t("foot.unofficial")}</p>
  <p>{self.t("foot.mit")} {self.t("foot.gpu")}</p>
</footer>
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

    def board(self, count: int = 8) -> str:
        """The cards with the most game logs, fastest first: a chart that needs no script."""
        cards = sorted(self.data["cards"], key=lambda c: (-c["logs"], c["name"]))
        cards = sorted((c for c in cards if c["fps"] is not None), key=lambda c: -c["logs"])[:count]
        cards.sort(key=lambda c: (-c["fps"], -(c["low"] or 0), c["name"]))
        top = max([60, *(c["fps"] for c in cards)])
        rows = []
        for c in cards:
            label = f'{c["name"]}: {self.t("perf.avg")} {c["fps"]:g}'
            mark = ""
            if c["low"] is not None:
                label += f', {self.t("perf.low")} {c["low"]:g}'
                mark = f'<span class="mark" style="left:{100 * c["low"] / top:.1f}%"></span>'
            rows.append(
                f'<div class="chart-row" role="img" aria-label="{escape(label, quote=False)}">'
                f'<span class="name">{escape(c["name"])}</span><div class="track">'
                f'<span class="bar" style="width:{100 * c["fps"] / top:.1f}%"></span>{mark}</div>'
                f'<span class="value">{c["fps"]:g}</span></div>'
            )
        return "".join(rows)

    def shot(self, name: str, lazy: bool = True) -> str:
        alt = self.t("tour.alt", name=self.strings.get("tour." + name) or self.english["tour." + name])
        css, extra = ("shot", ' loading="lazy"') if lazy else ("", "")
        return (f'<img class="{css}" src="{self.root}shots/{self.lang}-{name}.webp" width="1280" height="720" '
                f'alt="{alt}"{extra}>')

    def home(self) -> str:
        root = self.root
        packages, buttons = {}, []
        for suffix, _ in PACKAGES:
            a = self.asset(suffix)
            if a:
                packages[suffix] = {"url": a["browser_download_url"], "size": a["size"]}
        labels = {k: self.strings.get(f"hero.download_{k}") or self.english[f"hero.download_{k}"]
                  for k in ("windows", "linux", "arm")}
        for system, suffix in (("windows", "windows-x64.zip"), ("linux", "x86_64.AppImage")):
            found = packages.get(suffix)
            url = escape(found["url"]) if found else href("download")
            size = f'{round(found["size"] / 1048576)} MB' if found else ""
            ghost = "" if system == "windows" else " ghost"
            buttons.append(f'<div data-get="{system}"><a class="btn{ghost}" href="{url}">{self.t("hero.download_" + system)}</a>'
                           f'<span class="size">{size}</span></div>')

        tabs, screens = [], []
        for i, name in enumerate(SHOTS):
            on = "true" if i == 0 else "false"
            tabs.append(
                f'<button type="button" role="tab" id="tab-{name}" aria-controls="screen-{name}" aria-selected="{on}">'
                f'<b>{self.t("tour." + name)}</b><span>{self.t(f"tour.{name}.v")}</span></button>'
            )
            screens.append(
                f'<a id="screen-{name}" role="tabpanel" aria-labelledby="tab-{name}" href="{root}shots/{self.lang}-{name}.webp">'
                f'{self.shot(name, lazy=i > 0)}</a>'
            )
        extras = "".join(
            f'<div><dt>{self.t(f"adds.{k}")}</dt><dd>{self.t(f"adds.{k}.v")}</dd></div>'
            for k in ("display", "upscaling", "controls", "play", "mods", "languages")
        )
        cards = sorted(self.data["cards"], key=lambda c: c["name"])
        options = "".join(f'<option value="{i}">{escape(c["name"])}</option>' for i, c in enumerate(cards))
        steps = "".join(f'<li><h3>{self.t(f"steps.{i}")}</h3><p>{self.t(f"steps.{i}.v")}</p></li>' for i in (1, 2, 3))
        req = "".join(
            f'<div><dt>{self.t(f"dl.req.{k}")}</dt><dd>{self.t(f"dl.req.{k}.v")}</dd></div>'
            for k in ("os", "cpu", "gpu", "ram", "disk", "game")
        )
        body = f"""
<section class="hero">
  <div>
    <h1>{self.t("hero.title")}</h1>
    <p class="lead">{self.t("hero.lead")}</p>
    <div class="get">{"".join(buttons)}</div>
    <p class="fine">{self.released_line("hero.released")} <a href="{href("download")}">{self.t("hero.other")}</a></p>
    <p class="fine">{self.t("hero.own")}</p>
  </div>
  <img class="art" src="{root}assets/flag.svg" width="638" height="552" alt="">
</section>
{data_script("packages", {"files": packages, "labels": labels})}

<section class="band launcher">
  <h2>{self.t("tour.title")}</h2>
  <div class="tabs" role="tablist" aria-orientation="vertical">{"".join(tabs)}</div>
  <div class="screens">{"".join(screens)}<p>{self.t("tour.lead", v=SHOTS_VERSION)}</p></div>
</section>

<section class="band alt">
  <h2>{self.t("adds.title")}</h2>
  <p>{self.t("adds.lead")}</p>
  <dl class="extras">{extras}</dl>
</section>

<section class="band">
  <h2>{self.t("run.title")}</h2>
  <p>{self.t("run.lead")}</p>
  <div class="speed">
    <div>
      <p class="legend"><span class="key-avg"></span>{self.t("run.fps")}<span class="key-low"></span>{self.t("perf.low")}</p>
      <div dir="ltr">{self.board()}</div>
      <p class="hint">{self.t("perf.chart.note", a=self.data["releases"][0], b=self.data["releases"][1])}
        <a href="{href("performance")}">{self.t("run.all")}</a></p>
    </div>
    <div class="run">
      <label for="gpu">{self.t("run.pick")}</label>
      <select id="gpu"><option value="">{self.t("run.choose")}</option>{options}</select>
      <p class="hint">{self.t("run.missing")}</p>
      <div class="readout" hidden aria-live="polite">
        <dl>
          <div><dt>{self.t("run.speed")}</dt><dd data-r="speed"></dd></div>
          <div><dt>{self.t("run.fps")}</dt><dd data-r="fps"></dd></div>
          <div><dt>{self.t("run.low")}</dt><dd data-r="low"></dd></div>
          <div><dt>{self.t("run.problems")}</dt><dd data-r="problems"></dd></div>
        </dl>
        <p class="hint">{self.t("run.speed.note")}</p>
        <p class="hint" data-r="sample" data-template="{self.t("run.sample")}"></p>
      </div>
    </div>
  </div>
</section>
{data_script("cards", cards)}

<section class="band alt">
  <h2>{self.t("steps.title")}</h2>
  <ol class="steps">{steps}</ol>
  <p><a href="{WIKI}/Installation">{self.t("steps.guide")}</a></p>
</section>

<section class="band split">
  <div class="intro"><h2>{self.t("dl.req.title")}</h2></div>
  <dl class="spec">{req}</dl>
</section>

<section class="band split">
  <div class="intro"><h2>{self.t("status.title")}</h2><p>{self.t("status.lead")}</p>
    <p><a href="{href("issues")}">{self.t("status.more")}</a></p></div>
  <div>{self.known_problems()}
    <aside class="warn"><h3>{self.t("safe.title")}</h3><p>{self.t("safe.body")}</p>
      <p><a href="{REPO}/releases">github.com/adriadam10/mkw-recomp/releases</a></p></aside>
  </div>
</section>
"""
        return self.page("home", body)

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
  <div class="what"><h2>{self.t(key)}</h2><p class="file">{escape(a["name"])}</p>{sha}</div>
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
"""
        return self.page("mods", body, self.t("mods.title"))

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

    def not_found(self) -> str:
        body = f"""{self.head(self.t("nf.title"), self.t("nf.body"))}
<section class="band"><p><a class="btn small" href="{self.base}index.html">{self.t("nf.back")}</a></p></section>
"""
        return self.page("404", body, self.t("nf.title"))
