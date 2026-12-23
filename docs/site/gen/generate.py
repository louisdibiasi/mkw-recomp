#!/usr/bin/env python3
"""Builds the project's website into build/site: plain HTML, CSS and JavaScript for GitHub Pages.

Why: players look for a download, their graphics card and their error message; the repository answers all three,
spread over files that are read on GitHub. The site shows the same files, so it says nothing that they do not.

Usage: uv run docs/site/gen/generate.py [--out build/site] [--wiki DIR] [--offline]
       --wiki DIR   a clone of the repository's wiki, for the questions and troubleshooting of the help page
       --offline    do not ask GitHub for the latest release; use data/release.json
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sources  # noqa: E402
from pages import SHOTS, Site, href  # noqa: E402

SITE = HERE.parent
ROOT = SITE.parents[1]
URL = "https://adriadam10.github.io/mkw-recomp/"
BASE = "/mkw-recomp/"
# the order of the language menu
ORDER = ["en", "es", "pt-BR", "pt-PT", "de", "zh-CN", "vi", "hi", "ar"]


def load_strings() -> dict[str, dict]:
    found = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (SITE / "i18n").glob("*.json")}
    return {code: found[code] for code in ORDER if code in found}


def build(out: Path, wiki: Path | None = None, offline: bool = True) -> list[Path]:
    strings = load_strings()
    english = strings["en"]
    data = {
        "release": sources.release(SITE, offline),
        "changelog": sources.changelog(ROOT),
        "roadmap": sources.roadmap(ROOT),
        "cards": sources.cards(ROOT),
        "runs": sources.runs(ROOT),
        "releases": sources.releases_of_the_cards(ROOT),
        "faq": sources.wiki_entries(wiki, "FAQ"),
        "trouble": sources.wiki_entries(wiki, "Troubleshooting"),
    }
    # only a folder this script wrote (it has .nojekyll) or an empty one is replaced
    if out.exists() and any(out.iterdir()) and not (out / ".nojekyll").is_file():
        raise SystemExit(f"site: {out} is not empty and was not written by this script; choose another --out")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(SITE / "assets", out / "assets", ignore=shutil.ignore_patterns("README.md"))
    shutil.copy(ROOT / "docs/images/logo.svg", out / "assets/logo.svg")
    shutil.copytree(SITE / "shots", out / "shots", ignore=shutil.ignore_patterns("README.md"))
    (out / ".nojekyll").write_text("", encoding="utf-8")

    languages = {code: table["meta.lang_name"] for code, table in strings.items()}
    written = []
    for code, table in strings.items():
        # a language without screenshots of its own shows the English ones
        for shot in SHOTS:
            target = out / "shots" / f"{code}-{shot}.webp"
            if not target.exists():
                shutil.copy(out / "shots" / f"en-{shot}.webp", target)
        site = Site(code, table, english, languages, data, URL, BASE)
        folder = out if code == "en" else out / code
        folder.mkdir(exist_ok=True)
        pages = {
            "home": site.home, "download": site.download, "performance": site.performance, "help": site.help,
            "issues": site.issues, "mods": site.mods, "changelog": site.changelog, "roadmap": site.roadmap,
            "how": site.how, "contribute": site.contribute,
        }  # fmt: skip
        for name, make in pages.items():
            path = folder / href(name)
            path.write_text(make(), encoding="utf-8")
            written.append(path)
        if code == "en":
            (out / "404.html").write_text(site.not_found(), encoding="utf-8")
            written.append(out / "404.html")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build/site")
    parser.add_argument("--wiki", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    pages = build(args.out.resolve(), args.wiki, args.offline)
    print(f"site: {len(pages)} pages in {args.out}")


if __name__ == "__main__":
    main()
