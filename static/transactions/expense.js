function expenseDisplay() {
  const icons = new Map([...document.querySelectorAll(".icon-choice")]
    .map(button => [button.dataset.icon, button.querySelector("svg")]));
  const colors = new Map([...document.querySelectorAll(".swatch input")]
    .map(input => [input.value, input.closest(".swatch")]));
  function setIcon(target, entry) {
    const icon = icons.get(entry.icon_id);
    target.replaceChildren(...(icon ? [icon.cloneNode(true)] : []));
    target.style.cssText = colors.get(entry.color_id)?.style.cssText || "";
  }

  function formatMoney(value) {
    // Decimal strings from Django. All projections are calculated on the server.
    const [whole, fraction] = value?.split(".") || [];
    const cents = fraction && fraction !== "00" ? "," + fraction : "";
    return whole
      ? whole.replace("-", "−").replace(/\B(?=(\d{3})+(?!\d))/g, " ") + cents + " ₽"
      : "—";
  }

  function money(element, value) {
    element.textContent = formatMoney(value);
    element.classList.toggle("negative", value?.startsWith("-") || false);
  }

  return { money, formatMoney, setIcon };
}

function setupMovementSettings(form) {
  const toggle = form.querySelector(".expense-settings-toggle");
  const panel = form.querySelector(".movement-settings");
  const day = form.elements.effective_date;
  const showSettings = setupDisclosure(toggle, panel);
  panel.querySelector(".expense-calendar")?.addEventListener("click", () => {
    day.focus();
    day.showPicker?.();
  });
  return { panel, showSettings };
}

function setupAccountPicker(account) {
  const accountField = account.closest(".expense-field");
  let accountWasOpen = false;
  accountField.addEventListener("pointerdown", () => {
    // The browser dismisses the picker on pointerup, before our click handler runs.
    accountWasOpen = CSS.supports("selector(select:open)") && account.matches(":open");
  });
  accountField.addEventListener("click", event => {
    // Clicks on options bubble through the select when it uses base-select.
    if (account.contains(event.target) || account.disabled || !account.showPicker) return;
    event.preventDefault();
    if (accountWasOpen && event.detail) return;
    account.focus();
    account.showPicker();
  });
}

function setupMovementForm(type) {
  const income = type === "income";
  const dialog = document.getElementById(type + "-dialog");
  const form = dialog.querySelector("form");
  const find = selector => form.querySelector(selector);
  const { amount, account_id: account, income_source_id: choice,
    effective_date: day, effective_time: hour, comment } = form.elements;
  const tiles = find(".expense-tiles");
  const all = find(".expense-all");
  const picker = find("#" + type + "-picker");
  const search = find("[type=search]");
  const { panel, showSettings } = setupMovementSettings(form);
  const error = find("#" + type + "-error");
  const status = find("[role=status]");
  const warning = find(".expense-warning");
  const retry = find("[data-retry]");
  const { money, formatMoney, setIcon } = expenseDisplay();
  const createChoice = find("[data-create=source]");
  // Keep the empty-catalogue action in flow while search is open.
  const createResult = createChoice?.cloneNode(true);
  if (income) {
    createResult.hidden = false;
    picker.append(createResult);
  }
  const purpose = income ? null : setupExpenseEnvelope(form, { money, formatMoney, setIcon, changed, refresh });
  const unavailableSource = find("[data-source-unavailable]");
  let missing;
  let reviewAccount;
  let draft;
  let restoreChannel;
  let timer;
  let generation = 0;
  let confirmation;
  let again;
  const pendingChecks = new Set();

  function renderAccount() {
    const entry = draft.accounts.find(item => item.id === account.value);
    const icon = find(".expense-account .expense-icon");
    icon.hidden = !entry;
    if (entry) setIcon(icon, entry);
    day.min = entry?.opening_date || "";
    money(find(".expense-account strong"), entry?.balance);
    if (income) {
      money(find("[data-current]"), entry?.balance);
      money(find("[data-projected]"), amount.value ? null : entry?.balance);
      find("[data-income-free]").hidden = true;
      find("[data-income-gap]").hidden = true;
    }
  }

  function choiceButton(item) {
    const name = item.name;
    const button = document.createElement("button");
    button.type = "button";
    button.title = name;
    button.setAttribute("aria-pressed", String(item.id === choice.value));
    const icon = document.createElement("span");
    icon.className = "expense-icon";
    setIcon(icon, item);
    const caption = document.createElement("span");
    caption.textContent = name;
    button.append(icon, caption);
    button.addEventListener("click", () => {
      selectChoice(choice.value === item.id ? "" : item.id);
    });
    return button;
  }

  function showTiles() {
    const shortcutLimit = 3;
    const selected = draft.sources.find(item => item.id === choice.value);
    const shortcuts = draft.sources.slice(0, shortcutLimit);
    if (selected && !shortcuts.includes(selected)) shortcuts[shortcutLimit - 1] = selected;
    tiles.replaceChildren(...shortcuts.map(choiceButton));
    all.value = choice.value;
  }

  function selectChoice(id) {
    if (income) unavailableSource.hidden = true;
    choice.value = id;
    showTiles();
    picker.hidePopover();
    (tiles.querySelector('[aria-pressed=true]') || all).focus({ preventScroll: true });
    changed();
  }

  function filterChoices() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    const results = [];
    for (const item of draft.sources) {
      if (!item.name.toLocaleLowerCase("ru").includes(query)) continue;
      results.push(choiceButton(item));
    }
    find(".expense-results").replaceChildren(...results);
    find(".entry-empty").hidden = results.length > 0;
  }

  // The top layer escapes the scrolling modal body without changing its layout.
  function positionPicker() {
    const row = tiles.closest(".entry-choice").getBoundingClientRect();
    const viewport = window.visualViewport;
    const bottom = viewport ? viewport.offsetTop + viewport.height : window.innerHeight;
    const available = bottom - row.bottom - 16;
    const sheet = available < 250;
    picker.classList.toggle("bottom-sheet", sheet);
    picker.style.top = sheet ? "auto" : row.bottom + 8 + "px";
    picker.style.bottom = sheet ? window.innerHeight - bottom + "px" : "auto";
    picker.style.left = sheet ? "0" : row.left + "px";
    picker.style.width = sheet ? "100%" : row.width + "px";
    picker.style.maxHeight = (sheet ? (viewport?.height || window.innerHeight) - 16 : available) + "px";
  }

  if (income) picker.addEventListener("beforetoggle", event => {
    const open = event.newState === "open";
    all.setAttribute("aria-expanded", String(open));
    createChoice.inert = open;
    if (open) {
      search.value = "";
      filterChoices();
      positionPicker();
      window.addEventListener("resize", positionPicker);
      window.visualViewport?.addEventListener("resize", positionPicker);
      find(".modal-body").addEventListener("scroll", positionPicker);
    } else {
      window.removeEventListener("resize", positionPicker);
      window.visualViewport?.removeEventListener("resize", positionPicker);
      find(".modal-body").removeEventListener("scroll", positionPicker);
    }
  });

  function populate(data, accountId, choiceId, reset = false, initial = false) {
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
    if (income) {
      choice.value = data.sources.some(item => item.id === choiceId) ? choiceId : "";
      if (choiceId) unavailableSource.hidden = Boolean(choice.value);
      showTiles();
      picker.hidePopover();
      tiles.hidden = !tiles.childElementCount;
      createChoice.hidden = !tiles.hidden;
      if (!unavailableSource.hidden) picker.showPopover({ source: all });
    } else {
      purpose.populate(data, reset, initial);
    }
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
    showSettings(Boolean(missing) || (keep && previousDay !== data.effective_date));
    populate(data, missing?.accountId ?? (keep ? previousAccount : reviewAccount), "", true, !keep);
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
      if (panel.contains(field)) showSettings(true);
      (field.closest(".expense-pair, .expense-account, .entry-row, .expense-purpose") || field).after(error);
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
    if (!busy && !uncertain) purpose?.restoreLock();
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
    purpose?.payload(body);
    return body;
  }

  function invalidatePreview() {
    clearTimeout(timer);
    generation++;
  }

  function showProjection(data) {
    if (income) {
      money(find("[data-current]"), data.current_balance);
      money(find("[data-projected]"), data.projected_balance);
      for (const key of ["free", "gap"]) {
        const before = data[key + "_before"];
        const after = data[key + "_after"];
        find("[data-income-" + key + "]").hidden = !after ||
          (key === "gap" && [before, after].every(value => /^0(?:\.0+)?$/.test(value)));
        money(find("[data-" + key + "-before]"), before);
        money(find("[data-" + key + "-after]"), after);
      }
    } else {
      purpose.project(data.funding);
    }
  }

  function stale(data) {
    populate(data, account.value, choice?.value);
    changed();
    report("Бюджет изменился. Проверьте обновлённые данные перед сохранением.");
  }

  function changed(field) {
    invalidatePreview();
    clearFeedback();
    renderAccount();
    purpose?.invalidate(field);
    if (!account.value || !amount.value || !day.value || !hour.value) return;
    const version = generation;
    timer = setTimeout(async () => {
      try {
        const [code, data] = await request(form.dataset.preview, payload());
        if (version !== generation) return;
        if (code === 200) showProjection(data);
        if (code === 409 && data.draft) stale(data.draft);
        if (purpose && code === 422) reportPreviewError(data);
        if (purpose && code === 404) {
          reportPreviewError({});
          retry.hidden = false;
          retry.onclick = () => refresh("stale", null, "Проверьте счёт и конверт.");
        }
        if (purpose && code === 403) reportPreviewError({});
      } catch {
        if (purpose && generation === version) {
          reportPreviewError({});
          retry.hidden = false;
          retry.onclick = () => changed();
        }
      }
    }, 180);
  }

  function reportPreviewError(data) {
    const errors = Object.values(data.errors || {})[0];
    error.textContent = errors?.[0]?.message || "Не удалось проверить расход. Обновите данные.";
    error.hidden = false;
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
        kind === "source" && id ? String(id) : choice?.value);
      changed();
      const selected = tiles?.querySelector('[aria-pressed=true]');
      if (message) report(message);
      else (kind === "source" ? selected || all : account).focus();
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
      if (!reviewAccount) {
        for (const item of data.reconcile_accounts || []) pendingChecks.add(item.id);
      }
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
      const unavailable = income ? "Счёт или источник недоступны." : "Счёт или конверт недоступны.";
      refresh("stale", null, unavailable + " Проверьте обновлённый список.");
    } else if (data.draft) stale(data.draft);
    else if (warning && data.confirmation) {
      confirmation = data.confirmation;
      showProjection(data);
      warning.hidden = false;
      const notice = warning.querySelector("p");
      notice.textContent = "После покупки на счёте «" + account.selectedOptions[0].text + "» будет " +
        formatMoney(data.projected_balance) +
        ". Подтвердите расход с отрицательным остатком.";
      warning.scrollIntoView({ block: "nearest" });
      notice.focus({ preventScroll: true });
    } else if (data.errors) {
      const [name, errors] = Object.entries(data.errors)[0];
      const fields = { account_id: draft.accounts.length ? account : find("[data-create=account]"),
        income_source_id: all, envelope_id: purpose?.current(), subcategory_id: purpose?.current(),
        new_envelope: purpose?.current(), new_subcategory: purpose?.current(),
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
    // Let repeat entry finish before offering a check, including when its last draft is discarded.
    if (pendingChecks.size) {
      offerBalanceCheck(draft.accounts.filter(item => pendingChecks.has(item.id)),
        Boolean(document.querySelector("form.month")));
      pendingChecks.clear();
    }
    if (income) picker.hidePopover();
    purpose?.reset();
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
  if (income) picker.addEventListener("toggle", () => {
    if (picker.matches(":popover-open")) search.focus({ preventScroll: true });
  });
  if (income) search.addEventListener("input", filterChoices);
  if (income) search.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) {
      event.preventDefault();
      (find(".expense-results button") || createResult).click();
    }
  });
  form.addEventListener("input", event => {
    if (event.target !== search && !event.target.closest("[data-child-draft]")) changed(event.target);
  });
  setupAccountPicker(account);
  find("[data-switch]")?.addEventListener("click", () => {
    clearFeedback();
    account.focus();
    account.showPicker?.();
  });
  // The archive opens separately so the draft remains intact.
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
      const query = trigger === createResult ? search.value : "";
      if (income) picker.hidePopover();
      if (kind === "account" && (!day.value || day.value > day.max)) {
        report(income ? "Проверьте дату дохода." : "Проверьте дату расхода.", day);
        return;
      }
      document.dispatchEvent(new CustomEvent(type + ":create", { detail: {
        kind, search: query, date: day.value, accountId: account.value,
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
    if (!draft || form.matches("[aria-busy=true]") || !retry.hidden || (purpose && !purpose.canSubmit())) return;
    if (income && !unavailableSource.hidden) {
      picker.showPopover({ source: all });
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
  if (purpose?.requested) {
    const url = new URL(location.href);
    url.searchParams.delete("expense_envelope");
    history.replaceState(history.state, "", url);
    dialog.showModal();
    refresh();
  }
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
