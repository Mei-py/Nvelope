(() => {
  const find = (selector, root = document) => root.querySelector(selector);
  const form = find("#history-form");
  const fields = form.elements;
  const panel = find("[data-filters]");
  const toggle = find("[data-toggle-filters]");
  const clearAccount = find("[data-clear-account]");
  const error = find("[data-history-error]");
  const retry = find("[data-retry-history]");
  const dialog = find("#history-period");
  const dates = find("form", dialog);
  const controls = () => find("[data-period-controls]");
  const dateValues = () => Object.fromEntries(new FormData(dates));
  let period = controls().dataset.customRange === "true"
    ? dateValues() : {month: controls().dataset.currentMonth};
  let groups = [...fields.label.querySelectorAll("optgroup")];
  let pending, timer;

  function updateChoices() {
    const kind = fields.kind.value;
    const label = fields.label;
    const previous = label.value;
    label.disabled = kind === "transfer" || kind === "adjustment";
    find("[data-label-filter]").hidden = label.disabled;
    find("[data-label-title]").textContent = kind === "expense" ? "Категория"
      : kind === "income" ? "Источник дохода" : "Категория или источник";
    for (const group of groups) {
      group.remove();
      if (!kind || group.dataset.group === (kind === "income" ? "source" : "category")) {
        if (!label.disabled && group.children.length) label.append(group);
      }
    }
    label.value = previous;
    if (!label.value) label.selectedIndex = 0;
  }

  function updateFilters() {
    for (const button of panel.querySelectorAll("[data-clear-choice]")) {
      button.hidden = !fields[button.dataset.clearChoice].value;
    }
    const account = fields.account.selectedOptions[0];
    clearAccount.hidden = !account?.value;
    if (!clearAccount.hidden) {
      find("span", clearAccount).textContent = account.text;
      clearAccount.setAttribute("aria-label", `Снять фильтр по счёту «${account.text}»`);
    }
    const amount = fields.min_amount.value.trim() || fields.max_amount.value.trim();
    const count = [fields.kind.value, fields.account.value, fields.label.value, amount]
      .filter(Boolean).length;
    const badge = find("[data-filter-count]");
    badge.hidden = !count;
    badge.textContent = String(count);
  }

  function appendPage(next, root = document) {
    const days = find("[data-days]", root);
    const incoming = find("[data-days]", next);
    const button = find("[data-more]", root);
    const nextButton = find("[data-more]", next);
    if (next.dataset.continuesDay === "true") {
      const first = incoming.firstElementChild;
      find("[data-rows]", days.lastElementChild).append(...find("[data-rows]", first).children);
      first.remove();
    }
    days.append(...incoming.children);
    if (nextButton) button.dataset.more = nextButton.dataset.more;
    else button.remove();
  }

  function replacePage(html) {
    for (const selector of ["[data-net-summary]", "[data-summary]", "[data-results]"]) {
      find(selector).replaceWith(find(selector, html));
    }
    const next = find("[data-period-controls]", html);
    if (controls().textContent !== next.textContent ||
        controls().dataset.customRange !== next.dataset.customRange) {
      const focus = controls().contains(document.activeElement);
      controls().replaceWith(next);
      if (focus) find("[data-period]").focus({preventScroll: true});
    }
    for (const name of ["start", "end"]) {
      dates.elements[name].defaultValue = find("[name=" + name + "]", html).value;
    }
    // Newly created accounts, categories and sources are available immediately.
    const options = find("#history-form", html).elements;
    const account = fields.account.value;
    fields.account.replaceChildren(...options.account.children);
    fields.account.value = account;
    const choice = fields.label.value;
    for (const group of groups) group.remove();
    groups = [...options.label.querySelectorAll("optgroup")];
    updateChoices();
    fields.label.value = choice;
    if (!fields.label.value) fields.label.value = "";
    updateFilters();
  }

  async function load(cursor = "", restore = null) {
    clearTimeout(timer);
    pending?.abort();
    pending = new AbortController();
    const {signal} = pending;
    const body = new FormData(form);
    for (const [key, value] of Object.entries(period)) body.set(key, value);
    if (cursor) body.set("cursor", cursor);
    error.textContent = "";
    retry.hidden = true;
    find("[data-results]").inert = true;
    find("[data-results]").setAttribute("aria-busy", "true");
    const more = find("[data-more]");
    if (more) more.disabled = true;
    try {
      const request = () => fetch(form.action, {
        method: "POST", body, signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]),
      });
      const response = await request();
      if (signal.aborted) return;
      if (response.status === 409 && cursor) {
        await load();
        if (!error.textContent) notifySuccess("История изменилась. Список обновлён.");
        return;
      }
      if (response.redirected || response.status === 403) {
        error.textContent = "Сессия истекла. Обновите страницу.";
        return;
      }
      if (response.status === 400) {
        const data = await response.json();
        if (!signal.aborted) error.textContent = data.error;
        return;
      }
      if (!response.ok) throw new Error();
      const html = new DOMParser().parseFromString(await response.text(), "text/html");
      if (signal.aborted) return;
      if (cursor) appendPage(find("[data-results]", html));
      else {
        // A correction invalidates every cursor. Rebuild loaded batches before replacing the list.
        if (restore) {
          while (html.querySelectorAll("[data-row]").length < restore.count && find("[data-more]", html)) {
            body.set("cursor", find("[data-more]", html).dataset.more);
            const batch = await request();
            if (batch.status === 409) return load();
            if (!batch.ok || batch.redirected) throw new Error();
            const page = new DOMParser().parseFromString(await batch.text(), "text/html");
            if (signal.aborted) return;
            appendPage(find("[data-results]", page), html);
          }
        }
        replacePage(html);
        if (restore) {
          const target = document.querySelectorAll("[data-row] [data-operation]")[restore.index];
          if (!document.querySelector("dialog[open]") && document.activeElement === document.body) {
            (target || find("[data-more]") || toggle).focus({preventScroll: true});
          }
          window.scrollTo(0, restore.top);
        }
      }
    } catch {
      if (!signal.aborted) error.textContent = "Не удалось обновить операции. Повторите попытку.";
    } finally {
      if (!signal.aborted) {
        if (error.textContent) {
          find("[data-results]").hidden = true;
          find("[data-net-summary]").hidden = true;
          find("[data-summary]").hidden = true;
          retry.hidden = false;
        }
        find("[data-results]").inert = false;
        find("[data-results]").removeAttribute("aria-busy");
        if (more) more.disabled = false;
      }
    }
  }

  setupDisclosure(toggle, panel);
  panel.addEventListener("click", event => {
    const button = event.target.closest("[data-clear-choice]");
    if (!button) return;
    const field = fields[button.dataset.clearChoice];
    field.value = "";
    field.focus({preventScroll: true});
    field.dispatchEvent(new Event("input", {bubbles: true}));
  });
  form.addEventListener("submit", event => {
    event.preventDefault();
    load();
  });
  form.addEventListener("input", event => {
    if (event.target === fields.kind) updateChoices();
    updateFilters();
    if (event.target.matches("select")) return load();
    pending?.abort();
    clearTimeout(timer);
    find("[data-results]").inert = true;
    const more = find("[data-more]");
    if (more) more.disabled = true;
    timer = setTimeout(load, 250);
  });
  clearAccount.addEventListener("click", () => {
    fields.account.value = "";
    updateFilters();
    toggle.focus({preventScroll: true});
    load();
  });
  find("[data-reset]").addEventListener("click", () => {
    for (const field of form.querySelectorAll("select, input:not([type=hidden])")) field.value = "";
    updateChoices();
    updateFilters();
    load();
  });
  document.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.hasAttribute("data-more")) load(button.dataset.more);
    if (button.hasAttribute("data-period")) {
      dates.reset();
      dates.elements.end.setCustomValidity("");
      dialog.showModal();
    }
    if (button.hasAttribute("data-month")) {
      dialog.close();
      period = {month: button.dataset.month};
      load();
    }
  });
  find("[data-cancel]", dialog).addEventListener("click", () => dialog.close());
  dates.addEventListener("input", () => dates.elements.end.setCustomValidity(""));
  dates.addEventListener("submit", event => {
    event.preventDefault();
    const {start, end} = dateValues();
    if (start > end) {
      dates.elements.end.setCustomValidity("Дата окончания раньше даты начала.");
      dates.reportValidity();
      return;
    }
    dialog.close();
    period = {start, end};
    load();
  });
  document.addEventListener("movement-saved", () => load());
  document.addEventListener("operation-corrected", ({detail}) => {
    const rows = [...document.querySelectorAll("[data-row] [data-operation]")];
    load("", {count: rows.length, index: rows.indexOf(detail.trigger), top: window.scrollY});
  });
  document.addEventListener("account-available", () => load());
  updateChoices();
  updateFilters();
})();
