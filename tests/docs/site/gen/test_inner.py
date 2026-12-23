"""docs/site/gen/inner.py and assets/inner.js, issues.js: help, issues, changelog, how it works, contribute.

Why: these pages hide most of what they hold until the reader asks for it, so what has to be true is that nothing is
lost (no script, an address with #id, a search) and that text from GitHub stays text. The behaviour tests run the built
page in a headless Edge or Chrome and are skipped where neither is installed.

Run: uv run --with pytest pytest tests/docs/site/gen/test_inner.py
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from html import unescape
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "docs/site/gen"))

import generate  # noqa: E402
import sources  # noqa: E402
from chrome import DISCORD  # noqa: E402

BROWSERS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    *filter(None, map(shutil.which, ("msedge", "chromium", "chromium-browser", "google-chrome"))),
)
BROWSER = next((b for b in BROWSERS if Path(b).is_file()), None)
needs_browser = pytest.mark.skipif(not BROWSER, reason="no Edge or Chrome on this machine")

WIKI = {
    "FAQ": "## The game\n\n### Where is my save?\n\nIn the profile folder.\n\n### How do I update?\n\nPress Update.\n\n"
           "## Platforms\n\n### Steam Deck?\n\nIt runs.\n",
    "Troubleshooting": "## GPU crashes\n\n### The card hangs\n\nThe log ends with `zebracrossing`.\n",
}
VERSIONS = [e["version"] for e in sources.changelog(ROOT)]


def anchor(version: str) -> str:
    return "v" + version.replace(".", "-")


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    tmp = tmp_path_factory.mktemp("inner")
    wiki = tmp / "wiki"
    wiki.mkdir()
    for name, text in WIKI.items():
        (wiki / f"{name}.md").write_text(text, encoding="utf-8")
    generate.build(tmp / "site", wiki=wiki, offline=True)
    return tmp / "site"


def read(site: Path, name: str) -> str:
    return (site / name).read_text(encoding="utf-8")


def run_page(site: Path, name: str, probe: str, fragment: str = "", before: str = "") -> dict:
    """The page in a headless browser: `before` runs ahead of its scripts, `probe` after load and fills `out`."""
    html = read(site, name).replace('<meta charset="utf-8">', f'<meta charset="utf-8"><script>{before}</script>', 1)
    script = f"""<script>addEventListener("load", () => setTimeout(async () => {{
  const out = {{}};
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
  const seen = (s) => $$(s).filter((e) => e.getClientRects().length);
  const type = (s, v) => {{ $(s).value = v; $(s).dispatchEvent(new Event("input", {{ bubbles: true }})); }};
  try {{ {probe} }} catch (error) {{ out.error = String(error); }}
  const pre = document.createElement("pre");
  pre.id = "probe-result";
  pre.textContent = JSON.stringify(out);
  document.body.append(pre);
}}, 200));</script>"""
    harness = site / f"probe-{name}"
    harness.write_text(html.replace("</body>", script + "</body>"), encoding="utf-8")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        done = subprocess.run(
            [BROWSER, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
             "--window-size=1440,900", "--virtual-time-budget=5000", "--dump-dom",
             harness.as_uri() + (f"#{fragment}" if fragment else "")],
            capture_output=True, timeout=120, check=True)
    found = re.search(r'<pre id="probe-result">(.*?)</pre>', done.stdout.decode("utf-8"), re.S)
    assert found, "the probe did not run"
    out = json.loads(unescape(found[1]))
    assert "error" not in out, out["error"]
    return out


# ---- what is in the pages

def test_each_help_topic_has_a_chip_that_links_to_it(site):
    page = read(site, "help.html")
    chips = re.findall(r'<a class="topic-chip chip" href="#(topic-[a-z0-9-]+)"', page)
    assert chips == ["topic-faq-the-game", "topic-faq-platforms", "topic-troubleshooting-gpu-crashes"]
    for ident in chips:
        assert f'id="{ident}"' in page
    assert "assets/inner.css" in page and "assets/inner.js" in page


def test_every_version_keeps_its_address_and_the_newest_shows_its_summary(site):
    page = read(site, "changelog.html")
    for version in VERSIONS:
        assert page.count(f'id="{anchor(version)}"') == 1, version
    card = page.split(f'id="{anchor(VERSIONS[0])}"')[1].split("<details")[0]
    assert '<div class="summary' in card and "<p>" in card
    assert 'id="log-more"' in page


def test_the_issues_page_leads_to_github_without_javascript(site):
    page = read(site, "issues.html")
    assert re.search(rf'<noscript>.*?href="{sources.REPO}/issues".*?</noscript>', page, re.S)
    assert 'id="issue-labels"' in page and 'id="issue-more"' in page


def test_how_it_works_is_a_story_with_the_technical_table_folded_away(site):
    page = read(site, "how-it-works.html")
    story = page.split('<ol class="story">')[1].split("</ol>")[0]
    assert story.count("<li") == 5
    curious = page.split('<details class="curious')[1].split("</details>")[0]
    assert "AArch64" in curious and "SM86" in curious and "SM86" not in story


def test_contribute_has_a_card_for_each_way_and_the_pull_request_steps(site):
    page = read(site, "contribute.html")
    assert page.count('<li class="way') == 7
    assert DISCORD in page and f"{sources.REPO}/contribute" in page and f"{sources.REPO}/tree/main/docs/logic-hz" in page
    steps = page.split('<ol class="steps">')[1].split("</ol>")[0]
    assert steps.count("<li") == 5 and "git config core.hooksPath tools/git" in steps


def test_text_from_github_is_never_read_as_markup():
    script = (ROOT / "docs/site/assets/issues.js").read_text(encoding="utf-8")
    assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", script)


# ---- what the reader can do

@needs_browser
def test_help_shows_one_topic_and_searches_them_all(site):
    out = run_page(site, "help.html", """
      out.first = seen(".topic").map((t) => t.id);
      $$(".topic-chip")[1].click();
      out.second = seen(".topic").map((t) => t.id);
      out.current = $$(".topic-chip[aria-current]").map((c) => c.hash);
      type("#q", "zebracrossing");
      out.found = seen(".topic").map((t) => t.id);
      type("#q", "nothing-like-this");
      out.none = seen("#q-none").length;
      type("#q", "");
      out.back = seen(".topic").map((t) => t.id);
    """)
    assert out["first"] == ["topic-faq-the-game"]
    assert out["second"] == out["back"] == ["topic-faq-platforms"]
    assert out["current"] == ["#topic-faq-platforms"]
    assert out["found"] == ["topic-troubleshooting-gpu-crashes"] and out["none"] == 1


@needs_browser
def test_an_address_of_a_help_entry_opens_its_topic(site):
    out = run_page(site, "help.html", """
      out.shown = seen(".topic").map((t) => t.id);
      out.open = $$(".topic details[open]").map((d) => d.id);
    """, "troubleshooting-the-card-hangs")
    assert out == {"shown": ["topic-troubleshooting-gpu-crashes"], "open": ["troubleshooting-the-card-hangs"]}


@needs_browser
def test_older_releases_come_a_few_at_a_time(site):
    out = run_page(site, "changelog.html", """
      out.first = seen(".timeline > li").length;
      $("#log-more").click();
      out.more = seen(".timeline > li").length;
    """)
    assert out == {"first": 4, "more": 10}


@needs_browser
@pytest.mark.parametrize("version", [VERSIONS[0], VERSIONS[-1]])
def test_an_address_of_a_release_opens_its_notes(site, version):
    out = run_page(site, "changelog.html", f"""
      const target = document.getElementById("{anchor(version)}");
      const notes = target.tagName === "DETAILS" ? target : target.querySelector("details");
      out.open = notes.open;
      out.seen = target.getClientRects().length > 0;
    """, anchor(version))
    assert out == {"open": True, "seen": True}


ISSUES = [{"number": n, "title": "<img src=x onerror=alert(1)>" if n == 1 else f"Issue {n}", "comments": n % 3,
           "created_at": "2026-12-01T00:00:00Z", "labels": [{"name": "bug" if n <= 12 else "<b>ideas</b>"}]}
          for n in range(1, 26)]
GITHUB = f"window.fetch = async () => new Response({json.dumps(json.dumps(ISSUES))}.replaceAll('<', '\\u003c'));"


@needs_browser
def test_issues_come_ten_at_a_time_filtered_by_label(site):
    out = run_page(site, "issues.html", """
      out.first = $$("#issue-list > li").length;
      out.title = $("#issue-list h3").textContent;
      out.markup = $$("#issue-list img, #issue-list b, #issue-labels b").length;
      $("#issue-more").click();
      out.more = $$("#issue-list > li").length;
      $$("#issue-labels button").find((b) => b.textContent.startsWith("bug")).click();
      out.bugs = $$("#issue-list > li").length;
      out.pressed = $$('#issue-labels [aria-pressed="true"]').length;
      $("#issue-more").click();
      out.all = $$("#issue-list > li").length;
      out.done = seen("#issue-more").length;
    """, before=GITHUB)
    assert out == {"first": 10, "title": "<img src=x onerror=alert(1)>", "markup": 0, "more": 20, "bugs": 10,
                   "pressed": 1, "all": 12, "done": 0}


@needs_browser
def test_when_github_does_not_answer_the_page_says_so(site):
    out = run_page(site, "issues.html", """
      out.state = $("#issue-state").textContent.trim().length > 0;
      out.fallback = seen("#issue-fallback").length;
      out.filters = seen("#issue-labels").length + seen("#issue-q").length + seen("#issue-more").length;
    """, before="window.fetch = async () => new Response('', { status: 403 });")
    assert out == {"state": True, "fallback": 1, "filters": 0}
