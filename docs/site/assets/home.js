// The home page: the launcher's screens, the chart's makers and cards, and the sections that fill in when reached.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const locale = `${document.documentElement.lang}-u-nu-latn`;

  // only what this script will reveal again is ever hidden
  if (!still && "IntersectionObserver" in window) {
    document.documentElement.classList.add("anim");
    const seen = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        e.target.classList.add("in");
        seen.unobserve(e.target);
      }
    }, { threshold: 0.12 });
    $$("[data-rise]").forEach((el) => seen.observe(el));
  }

  // a left or right arrow moves through a row of tabs
  function tablist(tabs, choose) {
    tabs.forEach((tab, i) => {
      tab.tabIndex = i === 0 ? 0 : -1;
      tab.addEventListener("click", () => choose(tab, true));
      tab.addEventListener("keydown", (e) => {
        const rtl = document.documentElement.dir === "rtl";
        const step = { ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1 }[e.key];
        if (!step) return;
        e.preventDefault();
        const next = tabs[(i + step + tabs.length) % tabs.length];
        choose(next, true);
        next.focus();
      });
    });
  }
  function select(tabs, tab) {
    for (const t of tabs) {
      t.setAttribute("aria-selected", String(t === tab));
      t.tabIndex = t === tab ? 0 : -1;
    }
  }

  // ---- the launcher's screens: they advance by themselves until the reader chooses one
  const launcher = $(".launcher"), tabs = $$('.tabs [role="tab"]');
  const screen = (tab) => document.getElementById(tab.getAttribute("aria-controls"));
  function show(tab, chosen) {
    select(tabs, tab);
    for (const t of tabs) screen(t).classList.toggle("on", t === tab);
    $("#about").textContent = screen(tab).dataset.about;
    if (chosen) {
      launcher.classList.remove("auto");
      $("#hold").hidden = true;
    }
  }
  if (launcher && tabs.length) {
    show(tabs[0], false);
    tablist(tabs, show);
    const hold = $("#hold");
    if (still) hold.hidden = true;
    hold.addEventListener("click", (e) => {
      const held = launcher.classList.toggle("held");
      hold.setAttribute("aria-pressed", String(held));
      hold.textContent = held ? hold.dataset.play : hold.dataset.pause;
      // the slides wait while something here has the focus: a mouse click lets go of it, a key press keeps it
      if (e.detail > 0) hold.blur();
    });
    launcher.addEventListener("animationend", (e) => {
      if (e.animationName !== "fill") return;
      const at = tabs.findIndex((t) => t.getAttribute("aria-selected") === "true");
      show(tabs[(at + 1) % tabs.length], false);
    });
    // start counting only once the screens are in view
    if (!still && "IntersectionObserver" in window) {
      new IntersectionObserver((entries, watcher) => {
        if (!entries[0].isIntersecting) return;
        if (!hold.hidden) launcher.classList.add("auto");
        watcher.disconnect();
      }, { threshold: 0.5 }).observe($(".screens"));
    }
    const zoom = $("#zoom");
    if (zoom && zoom.showModal) {
      for (const link of $$("[data-zoom]")) {
        link.addEventListener("click", (e) => {
          if (e.ctrlKey || e.metaKey || e.shiftKey) return;
          e.preventDefault();
          const img = $("img", zoom);
          img.src = link.href;
          img.alt = $("img", link).alt;
          zoom.showModal();
        });
      }
      $("button", zoom).addEventListener("click", () => zoom.close());
      zoom.addEventListener("click", (e) => { if (e.target === zoom) zoom.close(); });
    }
  }

  // ---- speed: the maker's cards, and the figures of the one chosen
  const makers = $$('.vendors [role="tab"]'), detail = $(".detail");
  let counting = 0, settling = 0;
  function count(el, to) {
    cancelAnimationFrame(counting);
    if (still) { el.textContent = to.toLocaleString(locale); return; }
    const from = Number(el.dataset.value || 0), start = performance.now();
    el.dataset.value = String(to);
    // a page in the background gets no frames: show the figure anyway
    clearTimeout(settling);
    settling = setTimeout(() => { el.textContent = to.toLocaleString(locale); }, 600);
    const tick = (now) => {
      const t = Math.min(1, (now - start) / 450);
      const value = from + (to - from) * (1 - (1 - t) ** 3);
      el.textContent = (t === 1 ? to : Math.round(value)).toLocaleString(locale);
      if (t < 1) counting = requestAnimationFrame(tick);
    };
    counting = requestAnimationFrame(tick);
  }
  function pick(row) {
    const d = row.dataset;
    $$(".row").forEach((r) => r.setAttribute("aria-pressed", String(r === row)));
    $("h3", detail).textContent = d.name;
    count($("output", detail), Number(d.fps));
    const number = (v, digits) => Number(v).toLocaleString(locale, { minimumFractionDigits: digits, maximumFractionDigits: 2 });
    const facts = {
      low: d.low && number(d.low, 0),
      speed: d.speed && `${number(d.speed, 2)}x`,
      problems: d.problems && `${number(d.problems, 0)}%`,
      version: d.runVersion,
      res: d.res && `${d.res}p`,
      cpu: d.cpu,
    };
    for (const box of $$("[data-fact]", detail)) {
      const value = facts[box.dataset.fact];
      box.hidden = !value;
      $("dd", box).textContent = value || "";
    }
    const sample = $(".sample", detail);
    sample.hidden = !d.logs;
    if (d.logs) sample.textContent = detail.dataset.sample.replace("{logs}", d.logs).replace("{reviews}", d.reviews);
  }
  function maker(tab) {
    select(makers, tab);
    for (const t of makers) document.getElementById(t.getAttribute("aria-controls")).hidden = t !== tab;
    const rows = document.getElementById(tab.getAttribute("aria-controls"));
    rows.scrollTop = 0;
    const first = $(".row", rows);
    if (first) pick(first);
  }
  if (makers.length && detail) {
    detail.hidden = false;
    maker(makers[0]);
    tablist(makers, maker);
    $(".chart").addEventListener("click", (e) => {
      const row = e.target.closest(".row");
      if (row) pick(row);
    });
  }
})();
