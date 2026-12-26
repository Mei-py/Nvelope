(() => {
  const dialog = document.querySelector("#expense-dialog");
  const form = dialog.querySelector("form");
  const find = selector => form.querySelector(selector);
  const { amount, account_id: account, category_id: category,
    effective_date: day, effective_time: hour, comment } = form.elements;
  const tiles = find(".expense-tiles");
  const all = find(".expense-all");
  const picker = find("#expense-picker");
  const search = find("[type=search]");
  const clock = find(".expense-clock");
  const error = find("#expense-error");
  const status = find("[role=status]");
  const warning = find(".expense-warning");
  const retry = find("[data-retry]");
  const icons = new Map([...document.querySelectorAll(".icon-choice")]
    .map(button => [button.dataset.icon, button.querySelector("svg")]));
  const colors = new Map([...document.querySelectorAll(".swatch input")]
    .map(input => [input.value, input.closest(".swatch")]));
  let draft;
  let timer;
  let generation = 0;
  let confirmation;
  let again;

  function setIcon(target, entry) {
    const icon = icons.get(entry.icon_id);
    target.replaceChildren(...(icon ? [icon.cloneNode(true)] : []));
    target.style.cssText = colors.get(entry.color_id)?.style.cssText || "";
  }

  function money(element, value) {
    // Decimal strings from Django. All projections are calculated on the server.
    const [whole, fraction] = value?.split(".") || [];
    const cents = fraction && fraction !== "00" ? "," + fraction : "";
    element.textContent = whole
      ? whole.replace("-", "−").replace(/\B(?=(\d{3})+(?!\d))/g, " ") + cents + " ₽"
      : "—";
    element.classList.toggle("negative", whole?.startsWith("-") || false);
  }

  function renderAccount() {
    const entry = draft.accounts.find(item => item.id === account.value);
    const icon = find(".expense-account .expense-icon");
    icon.hidden = !entry;
    if (entry) setIcon(icon, entry);
    day.min = entry?.opening_date || "";
    money(find(".expense-account strong"), entry?.balance);
    money(find("[data-current]"), entry?.balance);
    money(find("[data-projected]"), amount.value ? null : entry?.balance);
  }

  function showTiles() {
    const selected = draft.categories.find(item => item.id === category.value);
    const choices = draft.categories.slice(0, 6);
    if (selected && !choices.includes(selected)) choices[5] = selected;
    tiles.hidden = !choices.length;
    tiles.replaceChildren(...choices.map(item => {
      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("aria-pressed", String(item === selected));
      const icon = document.createElement("span");
      icon.className = "expense-icon";
      setIcon(icon, item);
      button.append(icon, item.name);
      button.addEventListener("click", () => selectCategory(item.id));
      return button;
    }));
    all.value = category.value;
  }

  function selectCategory(id) {
    category.value = id;
    showTiles();
    togglePicker(false);
    tiles.querySelector('[aria-pressed=true]')?.focus({ preventScroll: true });
    changed();
  }

  function filterCategories() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    const results = [];
    for (const item of draft.categories) {
      const name = item.parent_name ? item.parent_name + " / " + item.name : item.name;
      if (!name.toLocaleLowerCase("ru").includes(query)) continue;
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = name;
      button.addEventListener("click", () => selectCategory(item.id));
      results.push(button);
    }
    find(".expense-results").replaceChildren(...results);
  }

  function togglePicker(open) {
    picker.hidden = !open;
    all.setAttribute("aria-expanded", String(open));
    find('[data-create=category]').hidden = !open && draft.categories.length > 0;
    if (open) {
      filterCategories();
      search.focus();
    } else search.value = "";
  }

  function toggleTime(open) {
    clock.setAttribute("aria-expanded", String(open));
    hour.hidden = !open;
    if (open) hour.focus();
  }

  function populate(data, accountId, categoryId) {
    draft = data;
    day.max = data.effective_date;
    account.replaceChildren(...data.accounts.map(entry => new Option(entry.name, entry.id)));
    account.value = accountId || data.accounts[0]?.id || "";
    find(".expense-account").hidden = !data.accounts.length;
    find("[data-create=account]").hidden = Boolean(data.accounts.length);
    category.value = data.categories.some(item => item.id === categoryId) ? categoryId : "";
    showTiles();
    togglePicker(false);
    renderAccount();
  }

  function start(data, keep = false) {
    const previousDay = day.value;
    const previousTime = hour.value;
    const previousAccount = account.value;
    form.reset();
    day.value = keep ? previousDay : data.effective_date;
    hour.value = keep && previousDay !== data.effective_date ? previousTime : data.effective_time;
    toggleTime(false);
    populate(data, keep ? previousAccount : "", "");
    for (const field of [day, hour, account]) field.dataset.initialValue = field.value;
    clearFeedback();
    if (keep) {
      status.textContent = "Расход сохранён";
      status.hidden = false;
    }
    find(".modal-body").scrollTop = 0;
    amount.focus();
  }

  function clearFeedback() {
    error.hidden = warning.hidden = retry.hidden = status.hidden = true;
    retry.before(error);
    confirmation = null;
    for (const field of form.querySelectorAll("[aria-invalid]")) {
      field.removeAttribute("aria-invalid");
      field.removeAttribute("aria-describedby");
    }
  }

  function report(message, field) {
    error.textContent = message;
    error.hidden = false;
    if (field) {
      (field.closest(".expense-pair, .expense-account, .expense-category-heading") || field).after(error);
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", error.id);
    }
    (field || error).focus();
  }

  function lock(busy, uncertain = false) {
    form.setAttribute("aria-busy", String(busy));
    for (const control of form.querySelectorAll("button,input,select")) {
      control.disabled = busy || (uncertain && !control.matches("[data-retry],[data-close]"));
    }
  }

  async function request(url, body) {
    const response = await fetch(url, {
      method: body ? "POST" : "GET",
      body,
      headers: { "X-Requested-With": "XMLHttpRequest" },
      redirect: "error",
      signal: AbortSignal.timeout(15000),
    });
    if ([403, 404].includes(response.status)) return [response.status, {}];
    return [response.status, await response.json()];
  }

  function payload() {
    const body = new FormData(form);
    body.set("submission_key", draft.submission_key);
    body.set("revision", draft.revision);
    return body;
  }

  function invalidatePreview() {
    clearTimeout(timer);
    generation++;
  }

  function showProjection(data) {
    money(find("[data-current]"), data.current_balance);
    money(find("[data-projected]"), data.projected_balance);
  }

  function stale(data) {
    populate(data, account.value, category.value);
    changed();
    report("Бюджет изменился. Проверьте обновлённые данные перед сохранением.");
  }

  function changed() {
    invalidatePreview();
    clearFeedback();
    renderAccount();
    if (!account.value || !amount.value || !day.value || !hour.value) return;
    const version = generation;
    timer = setTimeout(async () => {
      try {
        const [code, data] = await request(form.dataset.preview, payload());
        if (version !== generation) return;
        if (code === 200) showProjection(data);
        if (code === 409 && data.draft) stale(data.draft);
      } catch {
        // Leave the unknown balance blank. Save rechecks all fields and balances.
      }
    }, 180);
  }

  function retryAction(message, action) {
    lock(false, true);
    retry.hidden = false;
    retry.onclick = action;
    report(message);
    retry.focus();
  }

  async function refresh(kind, id) {
    invalidatePreview();
    lock(true);
    clearFeedback();
    try {
      const [code, data] = await request(form.action);
      if (code !== 200) throw new Error();
      lock(false);
      if (!kind) {
        start(data);
        return;
      }
      populate(data, kind === "account" ? String(id) : account.value,
        kind === "category" ? String(id) : category.value);
      changed();
      const selected = tiles.querySelector('[aria-pressed=true]');
      (kind === "category" && selected ? selected : account).focus();
    } catch {
      retryAction("Не удалось загрузить данные. Проверьте соединение.", () => refresh(kind, id));
    }
  }

  async function save(body) {
    invalidatePreview();
    clearFeedback();
    lock(true);
    let code, data;
    try {
      [code, data] = await request(form.action, body);
      if (![201, 403, 409, 422, 404].includes(code)) throw new Error();
    } catch {
      // The server might already have committed. Retry the exact same request.
      retryAction("Не удалось подтвердить сохранение. Проверьте соединение и повторите отправку.",
        () => save(body));
      return;
    }
    lock(false);
    if (code === 201) {
      if (again) start(data.draft, true);
      else {
        dialog.close();
        notifySuccess("Расход сохранён");
      }
    } else if (code === 403) {
      report("Доступ истёк. Войдите снова и проверьте данные.");
    } else if (data.draft) stale(data.draft);
    else if (data.confirmation) {
      confirmation = data.confirmation;
      showProjection(data);
      warning.hidden = false;
      const notice = warning.querySelector("p");
      notice.textContent = "После покупки на счёте будет " + find("[data-projected]").textContent +
        ". Подтвердите расход с отрицательным остатком.";
      warning.scrollIntoView({ block: "nearest" });
      notice.focus({ preventScroll: true });
    } else if (data.errors) {
      const [name, errors] = Object.entries(data.errors)[0];
      if (name === "effective_time") toggleTime(true);
      const fields = { account_id: account.value ? account : find("[data-create=account]"),
        category_id: tiles.hidden ? find("[data-create=category]") : all,
        effective_date: day, effective_time: hour, amount, comment };
      report(errors[0].message, fields[name]);
    } else report("Счёт или категория недоступны. Проверьте выбранные данные.");
  }

  document.querySelector("[data-open-expense]").addEventListener("click", () => {
    dialog.showModal();
    refresh();
  });
  dialog.addEventListener("close", () => {
    invalidatePreview();
    draft = null;
    retry.onclick = null;
    lock(false);
    clearFeedback();
  });
  all.addEventListener("click", () => togglePicker(picker.hidden));
  find(".expense-calendar").addEventListener("click", () => {
    day.focus();
    day.showPicker?.();
  });
  clock.addEventListener("click", () => toggleTime(hour.hidden));
  search.addEventListener("input", filterCategories);
  search.addEventListener("keydown", event => {
    if (event.key === "Enter") {
      event.preventDefault();
      (find(".expense-results button") || find("[data-create=category]")).click();
    }
  });
  form.addEventListener("input", event => {
    if (event.target !== search) changed();
  });
  find(".expense-account .expense-field").addEventListener("click", event => {
    if (event.target === account || account.disabled || !account.showPicker) return;
    event.preventDefault();
    account.focus();
    account.showPicker();
  });
  find("[data-switch]").addEventListener("click", () => {
    clearFeedback();
    account.focus();
    account.showPicker?.();
  });
  for (const trigger of form.querySelectorAll("[data-create]")) {
    trigger.addEventListener("click", () => {
      const kind = trigger.dataset.create;
      if (kind === "account" && (!day.value || day.value > day.max)) {
        report("Проверьте дату расхода.", day);
        return;
      }
      document.dispatchEvent(new CustomEvent("expense:create", { detail: {
        kind, search: search.value, date: day.value, accountId: account.value,
        revision: draft.revision, draft, done: id => refresh(kind, id),
      } }));
    });
  }
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!draft || form.matches("[aria-busy=true]") || !retry.hidden) return;
    again = event.submitter?.value === "again";
    save(payload());
  });
  find("[data-confirm]").addEventListener("click", () => {
    if (!confirmation) return;
    const body = payload();
    body.set("confirmation", confirmation);
    save(body);
  });
})();
