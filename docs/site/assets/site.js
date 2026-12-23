// Menus, the download for this system, the newest release and the small page helpers.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const json = (id) => { const el = document.getElementById(id); return el ? JSON.parse(el.textContent) : null; };

  const burger = $(".burger"), nav = $("#nav");
  burger.addEventListener("click", () => {
    burger.setAttribute("aria-expanded", String(nav.classList.toggle("open")));
  });
  // the header's menus: one open at a time, closed by a click elsewhere or Escape
  const menus = $$(".top details");
  document.addEventListener("click", (e) => {
    for (const m of menus) if (!m.contains(e.target)) m.open = false;
  });
  // a link to a part of this very page loads nothing, so the menus have to close themselves
  nav.addEventListener("click", (e) => {
    if (!e.target.closest("a")) return;
    for (const m of menus) m.open = false;
    nav.classList.remove("open");
    burger.setAttribute("aria-expanded", "false");
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    for (const m of menus) {
      if (!m.open) continue;
      m.open = false;
      $("summary", m).focus();
    }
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
      $("span", button).textContent = packages.labels[key];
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
    if (!files[SUFFIX.windows] || !files[SUFFIX.linux]) return;   // still uploading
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
