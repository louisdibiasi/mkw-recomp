// Menu, the download for this system, the newest release and the small page helpers.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const locale = `${document.documentElement.lang}-u-nu-latn`;
  const speed = (v) => v.toLocaleString(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const json = (id) => { const el = document.getElementById(id); return el ? JSON.parse(el.textContent) : null; };

  const burger = $(".burger"), nav = $("#nav");
  burger.addEventListener("click", () => {
    burger.setAttribute("aria-expanded", String(nav.classList.toggle("open")));
  });
  const lang = $(".lang");
  document.addEventListener("click", (e) => { if (!lang.contains(e.target)) lang.open = false; });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") lang.open = false; });

  // ---- the launcher's screens, one at a time
  const tabs = $$('.tabs [role="tab"]');
  function show(tab) {
    for (const t of tabs) {
      const on = t === tab;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    }
  }
  if (tabs.length) show(tabs[0]);
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => show(tab));
    tab.addEventListener("keydown", (e) => {
      const rtl = document.documentElement.dir === "rtl";
      const step = { ArrowDown: 1, ArrowUp: -1, ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const next = tabs[(i + step + tabs.length) % tabs.length];
      show(next);
      next.focus();
    });
  });

  // ---- which system is this: only Windows and Linux have a build
  const ua = navigator.userAgent;
  const arm = /aarch64|arm64/i.test(ua);
  const os = /Android|iPhone|iPad|Mac OS/.test(ua) ? "" : /Windows/.test(ua) ? "windows" : /Linux|X11/.test(ua) ? (arm ? "arm" : "linux") : "";
  const SUFFIX = { windows: "windows-x64.zip", linux: "x86_64.AppImage", arm: "aarch64.AppImage" };
  const packages = json("packages");
  const mine = $(`.packages li[data-suffix="${SUFFIX[os]}"]`);
  if (mine) mine.classList.add("yours");

  // the home page has a button for each system: the reader's own comes forward
  function offer(files) {
    if (!packages) return;
    for (const box of $$("[data-get]")) {
      const key = box.dataset.get === "linux" && os === "arm" ? "arm" : box.dataset.get;
      const file = files[SUFFIX[key]];
      if (!file) continue;
      const button = $("a", box);
      button.href = file.url;
      button.textContent = packages.labels[key];
      $(".size", box).textContent = `${Math.round(file.size / 1048576)} MB`;
      if (os) button.classList.toggle("ghost", key !== os);
    }
  }
  if (packages) offer(packages.files);

  // ---- a release newer than the one the site was built with
  async function latest() {
    const shown = $("[data-version]");
    if (!shown) return;
    let release;
    try {
      release = JSON.parse(sessionStorage.getItem("release") || "null");
    } catch { release = null; }
    if (!release) {
      try {
        const reply = await fetch("https://api.github.com/repos/adriadam10/mkw-recomp/releases/latest");
        if (!reply.ok) return;
        release = await reply.json();
        try { sessionStorage.setItem("release", JSON.stringify(release)); } catch { /* private window */ }
      } catch { return; }
    }
    const version = String(release.tag_name || "").replace(/^v/, "");
    const old = shown.textContent;
    if (!/^\d+(\.\d+)+$/.test(version) || version === old) return;
    const newer = version.localeCompare(old, undefined, { numeric: true }) > 0;
    if (!newer) return;
    const files = {};
    for (const a of release.assets || []) {
      if (!a.browser_download_url.startsWith("https://github.com/adriadam10/mkw-recomp/")) continue;
      files[a.name.replace(`mkw-recomp-${version}-`, "")] = { url: a.browser_download_url, size: a.size, name: a.name, digest: (a.digest || "").replace("sha256:", "") };
    }
    if (!files[SUFFIX.windows]) return;   // still uploading
    $$("[data-version]").forEach((el) => { el.textContent = version; });
    $$("[data-released]").forEach((el) => { el.textContent = el.dateTime = release.published_at.slice(0, 10); });
    for (const row of $$(".packages li")) {
      const file = files[row.dataset.suffix];
      if (!file) { row.hidden = true; continue; }
      $(".file", row).textContent = file.name;
      $(".size", row).textContent = `${Math.round(file.size / 1048576)} MB`;
      $("a.btn", row).href = file.url;
      const sha = $(".sha", row);
      if (sha) {
        sha.hidden = !file.digest;
        $("code", sha).textContent = $("button", sha).dataset.copy = file.digest;
      }
    }
    offer(files);
  }
  latest();

  for (const b of $$("[data-copy]")) {
    b.addEventListener("click", async () => {
      const label = b.textContent;
      try { await navigator.clipboard.writeText(b.dataset.copy); } catch { return; }
      b.textContent = b.dataset.done;
      setTimeout(() => { b.textContent = label; }, 1500);
    });
  }

  // ---- will it run: one card's numbers
  const picker = $("#gpu"), cards = json("cards");
  if (picker && cards) {
    const box = $(".readout");
    picker.addEventListener("change", () => {
      const c = cards[picker.value];
      box.hidden = !c;
      if (!c) return;
      const set = (k, v) => { $(`[data-r="${k}"]`, box).textContent = v; };
      set("speed", c.speed == null ? "–" : `${speed(c.speed)}x`);
      set("fps", c.fps == null ? "–" : c.fps.toLocaleString(locale));
      set("low", c.low == null ? "–" : c.low.toLocaleString(locale));
      set("problems", c.problems == null ? "–" : `${c.problems}%`);
      const sample = $('[data-r="sample"]', box);
      sample.textContent = sample.dataset.template.replace("{logs}", c.logs).replace("{reviews}", c.reviews);
    });
  }

  // ---- help: search the questions and errors
  const q = $("#q");
  if (q) {
    const entries = $$(".group details");
    q.addEventListener("input", () => {
      const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      for (const d of entries) {
        const text = d.textContent.toLowerCase();
        d.hidden = !words.every((w) => text.includes(w));
        if (!d.hidden) shown++;
        d.open = words.length > 0 && !d.hidden && q.value.length > 3 && d.hidden === false && shown <= 3;
      }
      for (const g of $$(".group")) g.hidden = !g.querySelector("details:not([hidden])");
      for (const s of $$("section.split")) {
        if (s.querySelector(".group")) s.hidden = !s.querySelector("details:not([hidden])");
      }
      $("#q-none").hidden = shown > 0;
    });
  }

  // a link to one entry or one version opens it
  function openTarget() {
    const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el && el.tagName === "DETAILS") { el.open = true; el.scrollIntoView(); }
  }
  addEventListener("hashchange", openTarget);
  openTarget();
})();
