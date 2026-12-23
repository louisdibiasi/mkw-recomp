// The open issues, asked from GitHub by the reader's browser. Titles and labels are written by anyone: text only.
(() => {
  const list = document.getElementById("issue-list"), state = document.getElementById("issue-state");
  const q = document.getElementById("issue-q");
  const API = "https://api.github.com/repos/adriadam10/mkw-recomp/issues?state=open&per_page=100&page=";
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  };
  let issues = [];

  function draw() {
    const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    const shown = issues.filter((i) => words.every((w) => i.search.includes(w)));
    list.replaceChildren(...shown.map((i) => {
      const li = el("li"), a = el("a", "", i.title), meta = el("p");
      a.href = `https://github.com/adriadam10/mkw-recomp/issues/${Number(i.number)}`;
      for (const label of i.labels) meta.append(el("span", "tag", label));
      meta.append(`#${i.number}. ${state.dataset.opened.replace("{d}", i.date)}. ${state.dataset.comments.replace("{n}", i.comments)}`);
      li.append(a, meta);
      return li;
    }));
    state.textContent = shown.length ? "" : state.dataset.empty;
  }

  async function load() {
    try {
      const cached = JSON.parse(sessionStorage.getItem("issues") || "null");
      if (cached) return cached;
    } catch { /* storage not available */ }
    const all = [];
    for (let page = 1; page <= 4; page++) {
      const reply = await fetch(API + page);
      if (!reply.ok) throw new Error(String(reply.status));
      const rows = await reply.json();
      all.push(...rows.filter((r) => !r.pull_request).map((r) => ({
        number: r.number, title: r.title, comments: r.comments, date: r.created_at.slice(0, 10),
        labels: r.labels.map((l) => l.name),
      })));
      if (rows.length < 100) break;
    }
    try { sessionStorage.setItem("issues", JSON.stringify(all)); } catch { /* storage not available */ }
    return all;
  }

  load().then((rows) => {
    issues = rows.map((r) => ({ ...r, search: `#${r.number} ${r.title} ${r.labels.join(" ")}`.toLowerCase() }));
    q.addEventListener("input", draw);
    draw();
  }, () => { state.textContent = state.dataset.failed; });
})();
