(() => {
  const root = document.querySelector("[data-envelope-overview]");
  const nav = document.querySelector("[data-warning-nav]");
  if (nav) {
    const required = document.querySelector("[data-required-warning]");
    const pages = [...document.querySelectorAll("[data-envelope-warning]")];
    let active = pages.find(node => !node.hidden);
    let navigated = false;
    function show(step = 0) {
      const available = pages.filter(node => node !== required || node.dataset.ready);
      if (!available.length) return;
      if (step) navigated = true;
      const index = (available.indexOf(active) + step + available.length) % available.length;
      active = available[index];
      for (const page of pages) page.hidden = page !== active;
      nav.hidden = available.length < 2;
      nav.querySelector("span").textContent = (index + 1) + " / " + available.length;
    }
    nav.firstElementChild.onclick = () => show(-1);
    nav.lastElementChild.onclick = () => show(1);
    show();
    if (required) {
      const token = document.querySelector("[name=csrfmiddlewaretoken]");
      fetch(required.dataset.requiredWarning, {
        method: "POST", redirect: "error", headers: {"X-CSRFToken": token.value},
      }).then(response => response.ok ? response.json() : null).then(result => {
        if (!result || result.revision !== root.dataset.revision || !result.gap) return;
        required.querySelector("[data-required-gap]").textContent =
          (result.gap / 100).toLocaleString("ru-RU") + " ₽";
        required.dataset.ready = "1";
        if (!navigated && !active?.contains(document.activeElement)) active = pages[0];
        show();
      }).catch(() => { /* Keep the server-rendered warnings available offline. */ });
    }
  }
  const find = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const search = find("[data-search]");
  const type = find("[data-type-filter]");
  const favorite = find("[data-favorite-filter]");
  const balance = find("[data-balance-filter]");
  const sort = find("[data-sort]");
  const foldButtons = all("[data-fold-all]");
  const choices = all("[data-pick-group]");
  const groups = all("[data-envelope-group]").map(node => ({
    node,
    toggle: node.querySelector("[data-fold-group]"),
    body: node.querySelector("[data-group-body]"),
    cards: [...node.querySelectorAll("[data-envelope-card]")].map(card => ({
      node: card,
      name: card.querySelector("h3").textContent.toLocaleLowerCase("ru"),
      kopecks: Number(card.dataset.balance),
    })),
  }));

  function setExpanded(group, expanded) {
    group.toggle.setAttribute("aria-expanded", String(expanded));
    group.body.hidden = !expanded;
  }

  function syncFolding() {
    const visible = groups.filter(group => !group.node.hidden);
    const open = visible.some(group => !group.body.hidden);
    const label = open ? "Свернуть все" : "Развернуть все";
    for (const button of foldButtons) {
      button.disabled = visible.length === 0;
      button.setAttribute("aria-label", label);
    }
    find("[data-fold-label]").textContent = label;
  }

  for (const group of groups) {
    group.toggle.addEventListener("click", () => {
      setExpanded(group, group.body.hidden);
      syncFolding();
    });
  }
  for (const button of foldButtons) {
    button.addEventListener("click", () => {
      const shown = groups.filter(group => !group.node.hidden);
      const expand = shown.every(group => group.body.hidden);
      for (const group of shown) setExpanded(group, expand);
      syncFolding();
    });
  }

  const collator = new Intl.Collator("ru", {numeric: true});
  const comparisons = {
    "name-asc": (a, b) => collator.compare(a.name, b.name),
    "name-desc": (a, b) => collator.compare(b.name, a.name),
    "balance-asc": (a, b) => a.kopecks - b.kopecks,
    "balance-desc": (a, b) => b.kopecks - a.kopecks,
  };

  function reorder() {
    const compare = comparisons[sort.value];
    for (const {body, cards} of groups) {
      if (cards.length < 2) continue;
      const ordered = compare ? [...cards].sort(compare) : cards;
      body.append(...ordered.map(card => card.node));
    }
    find('[data-panel-toggle="sort"]').classList.toggle("is-active", Boolean(compare));
  }

  function render() {
    const query = search.value.trim().replace(/\s+/g, " ").toLocaleLowerCase("ru");
    const filtering = Boolean(query) || favorite.checked || balance.value !== "all";
    let count = 0;
    for (const group of groups) {
      const selected = type.value === "all" || group.node.dataset.envelopeGroup === type.value;
      let matches = 0;
      for (const card of group.cards) {
        const status = card.kopecks < 0 ? "negative" : card.kopecks > 0 ? "positive" : "zero";
        card.node.hidden = !card.name.includes(query) || (favorite.checked && card.node.dataset.favorite !== "true") ||
          (balance.value !== "all" && balance.value !== status);
        if (!card.node.hidden) matches++;
      }
      group.node.hidden = !selected || (filtering && !matches);
      if (!group.node.hidden) count += matches;
      group.node.querySelector("[data-group-count]").textContent = matches;
    }
    for (const choice of choices) {
      choice.setAttribute("aria-pressed", String(choice.dataset.pickGroup === type.value));
    }
    const label = type.selectedOptions[0].textContent;
    find("[data-current-group]").textContent = label;
    find("[data-result-title]").textContent = label;
    find("[data-result-count]").textContent = count;
    find("[data-match-status]").textContent = "Найдено конвертов: " + count;
    find("[data-no-results]").hidden = !filtering || count > 0;
    find('[data-panel-toggle="filters"]').classList.toggle("is-active",
      type.value !== "all" || favorite.checked || balance.value !== "all");
    syncFolding();
  }

  const panels = all("[data-panel-toggle]").map(button => ({
    button, panel: document.getElementById(button.getAttribute("aria-controls")),
  }));
  function showPanel(active) {
    for (const {button, panel} of panels) {
      panel.hidden = button !== active;
      button.setAttribute("aria-expanded", String(!panel.hidden));
    }
  }

  for (const {button, panel} of panels) {
    button.addEventListener("click", () => {
      showPanel(panel.hidden ? button : null);
      if (panel.hidden) return;
      if (panel.dataset.panel === "groups") {
        const nav = document.querySelector("nav");
        if (panel.getBoundingClientRect().bottom > nav.getBoundingClientRect().top) {
          button.parentElement.scrollIntoView({block: "start"});
        }
        const selected = panel.querySelector("[aria-pressed=true]");
        panel.scrollTop = selected.offsetTop - (panel.clientHeight - selected.offsetHeight) / 2;
        selected.focus({preventScroll: true});
      } else {
        panel.querySelector("select").focus();
      }
    });
  }
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    const active = panels.find(item => !item.panel.hidden);
    if (!active) return;
    showPanel(null);
    active.button.focus();
  });
  document.addEventListener("click", event => {
    if (!event.target.closest("[data-panel], [data-panel-toggle]")) showPanel(null);
  });
  // Moving focus out of the overlaid phone picker must reveal the control underneath.
  document.addEventListener("focusin", event => {
    if (!find('[data-panel="groups"]').hidden && !event.target.closest(".envelope-compact")) {
      showPanel(null);
    }
  });
  matchMedia("(min-width: 1140px)").addEventListener("change", () => showPanel(null));

  for (const choice of choices) {
    choice.addEventListener("click", () => {
      type.value = choice.dataset.pickGroup;
      render();
      showPanel(null);
      if (choice.closest("[data-panel]")) find('[data-panel-toggle="groups"]').focus();
      const catalogue = find(".envelope-catalogue");
      if (catalogue.getBoundingClientRect().top < 0) catalogue.scrollIntoView({block: "start"});
    });
  }
  for (const button of all("[data-reset]")) {
    button.addEventListener("click", () => {
      search.value = "";
      type.value = balance.value = "all";
      favorite.checked = false;
      sort.value = "default";
      reorder();
      render();
      showPanel(null);
      search.focus();
    });
  }
  search.addEventListener("input", render);
  root.addEventListener("favorite-changed", render);
  for (const control of [type, favorite, balance]) control.addEventListener("change", render);
  sort.addEventListener("change", reorder);
  render();
})();
