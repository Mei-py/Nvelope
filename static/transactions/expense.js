function setupMovementForm(type) {
  const income = type === "income";
  const itemType = income ? "source" : "category";
  const list = income ? "sources" : "categories";
  const dialog = document.getElementById(type + "-dialog");
  const form = dialog.querySelector("form");
  const find = selector => form.querySelector(selector);
  const { amount, account_id: account, [income ? "income_source_id" : "category_id"]: choice,
    effective_date: day, effective_time: hour, comment } = form.elements;
  const tiles = find(".expense-tiles");
  const all = find(".expense-all");
  const picker = find("#" + type + "-picker");
  const search = find("[type=search]");
  const clock = find(".expense-clock");
  const error = find("#" + type + "-error");
  const status = find("[role=status]");
  const warning = find(".expense-warning");
  const retry = find("[data-retry]");
  const icons = new Map([...document.querySelectorAll(".icon-choice")]
    .map(button => [button.dataset.icon, button.querySelector("svg")]));
  const colors = new Map([...document.querySelectorAll(".swatch input")]
    .map(input => [input.value, input.closest(".swatch")]));
  const createChoice = find("[data-create=" + itemType + "]");
  const unavailableSource = find("[data-source-unavailable]");
  let missing;
  let reviewAccount;
  let draft;
  let restoreChannel;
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
    if (income) find(".income-excluded").hidden = entry?.include_in_budget !== false;
    day.min = entry?.opening_date || "";
    money(find(".expense-account strong"), entry?.balance);
    money(find("[data-current]"), entry?.balance);
    money(find("[data-projected]"), amount.value ? null : entry?.balance);
  }

  function showTiles() {
    const selected = draft[list].find(item => item.id === choice.value);
    const choices = draft[list].slice(0, 6);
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
      button.addEventListener("click", () => selectChoice(income && selected === item ? "" : item.id));
      return button;
    }));
    all.value = choice.value;
  }

  function selectChoice(id) {
    if (income) unavailableSource.hidden = true;
    choice.value = id;
    showTiles();
    togglePicker(false);
    (tiles.querySelector('[aria-pressed=true]') || all).focus({ preventScroll: true });
    changed();
  }

  function filterChoices() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    const results = [];
    for (const item of draft[list]) {
      const name = item.parent_name ? item.parent_name + " / " + item.name : item.name;
      if (!name.toLocaleLowerCase("ru").includes(query)) continue;
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = name;
      button.addEventListener("click", () => selectChoice(item.id));
      results.push(button);
    }
    find(".expense-results").replaceChildren(...results);
  }

  function togglePicker(open) {
    picker.hidden = !open;
    all.setAttribute("aria-expanded", String(open));
    createChoice.hidden = !open && draft[list].length > 0;
    if (open) {
      filterChoices();
      search.focus();
    } else search.value = "";
  }

  function toggleTime(open) {
    clock.setAttribute("aria-expanded", String(open));
    hour.hidden = !open;
    if (open) hour.focus();
  }

  function populate(data, accountId, choiceId) {
    if (draft?.can_restore && data.accounts.length) {
      document.dispatchEvent(new Event("account-available"));
    }
    draft = data;
    for (const button of document.querySelectorAll("[data-open-transfer]")) {
      button.disabled = data.accounts.length < 2;
    }
    day.max = data.effective_date;
    account.replaceChildren(...data.accounts.map(entry => new Option(entry.name, entry.id)));
    account.value = accountId || data.accounts[0]?.id || "";
    find(".expense-account").hidden = !data.accounts.length;
    const createAccount = find("[data-create=account]");
    createAccount.hidden = Boolean(data.accounts.length);
    createAccount.textContent = data.can_restore ? "Создать счёт" : "Создать первый счёт";
    find("[data-restore-account]").hidden = !data.can_restore;
    choice.value = data[list].some(item => item.id === choiceId) ? choiceId : "";
    if (income && choiceId) unavailableSource.hidden = Boolean(choice.value);
    showTiles();
    togglePicker(income && !unavailableSource.hidden);
    renderAccount();
  }

  function start(data, keep = false) {
    const previousDay = day.value;
    const previousTime = hour.value;
    const previousAccount = account.value;
    form.reset();
    if (income) unavailableSource.hidden = true;
    day.value = missing?.date ?? (keep ? previousDay : data.effective_date);
    hour.value = missing ? "" : (keep && previousDay !== data.effective_date ? previousTime : data.effective_time);
    toggleTime(Boolean(missing));
    populate(data, missing?.accountId ?? (keep ? previousAccount : reviewAccount), "");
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
    if (warning) warning.hidden = true;
    error.hidden = retry.hidden = status.hidden = true;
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
    body.set("submission_key", missing ? draft.income_key : draft.submission_key);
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
    populate(data, account.value, choice.value);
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

  async function refresh(kind, id, message) {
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
      populate(data, kind === "account" && id ? String(id) : account.value,
        kind === itemType && id ? String(id) : choice.value);
      changed();
      const selected = tiles.querySelector('[aria-pressed=true]');
      if (message) report(message);
      else (kind === itemType ? selected || all : account).focus();
    } catch {
      retryAction("Не удалось загрузить данные. Проверьте соединение.", () => refresh(kind, id, message));
    }
  }

  async function save(body) {
    invalidatePreview();
    clearFeedback();
    lock(true);
    let code, data;
    try {
      [code, data] = await request(missing ? form.dataset.missing : form.action, body);
      if (![201, 403, 409, 422, 404].includes(code)) throw new Error();
    } catch {
      // The server might already have committed. Retry the exact same request.
      retryAction("Не удалось подтвердить сохранение. Проверьте соединение и повторите отправку.",
        () => save(body));
      return;
    }
    lock(false);
    if (code === 201) {
      document.dispatchEvent(new CustomEvent("movement-saved", {detail: type}));
      if (again) start(data.draft, true);
      else {
        dialog.close();
        if (missing) {
          missing.done(data.id);
          missing = null;
        }
        else notifySuccess(income ? "Доход сохранён" : "Расход сохранён");
      }
    } else if (code === 403) {
      report("Доступ истёк. Войдите снова и проверьте данные.");
    } else if (code === 404) {
      const unavailable = income ? "Счёт или источник недоступны." : "Счёт или категория недоступны.";
      refresh("stale", null, unavailable + " Проверьте обновлённый список.");
    } else if (data.draft) stale(data.draft);
    else if (warning && data.confirmation) {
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
      const fields = { account_id: draft.accounts.length ? account : find("[data-create=account]"),
        income_source_id: all, category_id: tiles.hidden ? createChoice : all,
        effective_date: day, effective_time: hour, amount, comment };
      report(errors[0].message, fields[name]);
    } else report("Проверьте выбранные данные.");
  }

  for (const trigger of document.querySelectorAll("[data-open-" + type + "]")) {
    trigger.addEventListener("click", () => {
      dialog.showModal();
      refresh();
    });
  }
  dialog.addEventListener("open-for-reconciliation", ({detail}) => {
    reviewAccount = detail.accountId;
    dialog.showModal();
    refresh();
  });
  dialog.addEventListener("close", () => {
    reviewAccount = null;
    restoreChannel?.close();
    invalidatePreview();
    // An inline source can commit even when the nested income is discarded.
    if (missing && draft?.revision !== missing.revision) missing.done();
    draft = null;
    missing = null;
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
  search.addEventListener("input", filterChoices);
  search.addEventListener("keydown", event => {
    if (event.key === "Enter") {
      event.preventDefault();
      (find(".expense-results button") || createChoice).click();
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
  find("[data-switch]")?.addEventListener("click", () => {
    clearFeedback();
    account.focus();
    account.showPicker?.();
  });
  // The archive opens separately so the amount, date and category remain in this draft.
  find("[data-restore-account]").addEventListener("click", () => {
    restoreChannel?.close();
    const original = draft;
    const afterRestore = () => {
      if (dialog.open && draft === original && draft?.can_restore) refresh("account");
    };
    if (!("BroadcastChannel" in window)) {
      window.addEventListener("focus", afterRestore, { once: true });
      return;
    }
    const channel = new BroadcastChannel("nvelope-account-restored");
    restoreChannel = channel;
    channel.onmessage = () => {
      channel.close();
      afterRestore();
    };
  });
  for (const trigger of form.querySelectorAll("[data-create]")) {
    trigger.addEventListener("click", () => {
      const kind = trigger.dataset.create;
      if (kind === "account" && (!day.value || day.value > day.max)) {
        report(income ? "Проверьте дату дохода." : "Проверьте дату расхода.", day);
        return;
      }
      document.dispatchEvent(new CustomEvent(type + ":create", { detail: {
        kind, search: search.value, date: day.value, accountId: account.value,
        revision: draft.revision, draft, done: id => refresh(kind, id),
        setLoading(busy) {
          if (busy) invalidatePreview();
          lock(busy);
          if (!busy) changed();
        },
      } }));
    });
  }
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!draft || form.matches("[aria-busy=true]") || !retry.hidden) return;
    if (income && !unavailableSource.hidden) {
      togglePicker(true);
      return;
    }
    again = event.submitter?.value === "again";
    save(payload());
  });
  find("[data-confirm]")?.addEventListener("click", () => {
    if (!confirmation) return;
    const body = payload();
    body.set("confirmation", confirmation);
    save(body);
  });
  return {
    clearChoice: () => selectChoice(""),
    openMissing(detail) {
      missing = detail;
      dialog.showModal();
      start(detail.draft);
    },
  };
}

setupMovementForm("expense");
