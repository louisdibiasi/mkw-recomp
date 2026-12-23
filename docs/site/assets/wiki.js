// The wiki's filter box and, on a narrow screen, its folded sidebar. The pages read whole without it.
(() => {
  const root = document.querySelector("[data-wiki]");
  if (!root) return;
  const input = root.querySelector("#wiki-q");
  const none = root.querySelector(".wiki-none");
  const items = [...root.querySelectorAll("li[data-words]")];
  const narrow = window.matchMedia("(max-width: 900px)");
  const menus = [...root.querySelectorAll(".wiki-menu")];
  // a long list above the article hides the article on a phone; beside it, on a wide screen, it is open
  const fold = () => { for (const menu of menus) menu.open = !narrow.matches; };
  narrow.addEventListener("change", fold);
  fold();

  if (!input) return;
  function filter() {
    const terms = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const item of items) {
      const on = terms.every((term) => item.dataset.words.includes(term));
      item.hidden = !on;
      if (on) shown += 1;
    }
    if (none) none.hidden = shown > 0 || !terms.length;
    const pageList = menus[0];
    if (pageList && terms.length) pageList.open = true;
  }
  input.addEventListener("input", filter);
  filter(); // the browser may have kept the box's text across a reload or a step back
})();
