// Search, sort and category for the mod list. Every row is already in the page: this only hides and reorders them.
// The choice is kept in the address (?q=, ?sort=, ?category=), so that it can be shared and survives "back".
(() => {
  const root = document.querySelector("[data-mods]");
  if (!root) return;
  const search = root.querySelector("[data-q]");
  const sort = root.querySelector("[data-sort]");
  const category = root.querySelector("[data-category]");
  const count = root.querySelector("[data-count]");
  const none = root.querySelector("[data-none]");
  const list = root.querySelector(".mod-rows");
  if (!search || !sort || !category || !count || !none || !list) return;

  const rows = [...list.children];
  const number = (row, key) => Number(row.dataset[key]) || 0;
  // equal values keep the newest first, the order the page came in
  const BY = {
    new: (a, b) => number(a, "order") - number(b, "order"),
    likes: (a, b) => number(b, "likes") - number(a, "likes") || BY.new(a, b),
    views: (a, b) => number(b, "views") - number(a, "views") || BY.new(a, b),
  };
  // accents do not decide whether a name matches
  const fold = (text) => text.normalize("NFD").replace(/\p{Mn}/gu, "").toLowerCase();
  const found = new Map(rows.map((row) => [row, fold(row.dataset.find || "")]));

  const asked = new URLSearchParams(location.search);
  const known = (select, value) => [...select.options].some((option) => option.value === value);
  search.value = asked.get("q") || "";
  if (known(sort, asked.get("sort"))) sort.value = asked.get("sort");
  if (known(category, asked.get("category"))) category.value = asked.get("category");

  function keep() {
    const url = new URL(location.href);
    const values = { q: search.value.trim(), sort: sort.value === "new" ? "" : sort.value, category: category.value };
    for (const [key, value] of Object.entries(values)) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    try {
      history.replaceState(history.state, "", url);
    } catch {
      // a page opened from a file cannot rewrite its address: the list works without it
    }
  }

  function filter() {
    const terms = fold(search.value).split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const row of rows) {
      const on = (!category.value || row.dataset.category === category.value)
        && terms.every((term) => found.get(row).includes(term));
      row.hidden = !on;
      if (on) shown += 1;
    }
    count.textContent = (count.dataset.template || "{n}").replace("{n}", String(shown));
    none.hidden = shown > 0;
  }

  function order() {
    list.append(...[...rows].sort(BY[sort.value] || BY.new));
  }

  search.addEventListener("input", () => { filter(); keep(); });
  category.addEventListener("change", () => { filter(); keep(); });
  sort.addEventListener("change", () => { order(); keep(); });
  order();
  filter();
})();
