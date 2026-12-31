(() => {
  const dialog = document.getElementById("reconciliation-dialog");
  if (!dialog?.showModal) return;

  if (history.state?.reconciliationSaved) {
    const state = {...history.state};
    delete state.reconciliationSaved;
    history.replaceState(state, "");
    document.addEventListener("DOMContentLoaded", () => notifySuccess("Баланс сверен"));
  }

  const form = dialog.querySelector("form");
  const find = selector => form.querySelector(selector);
  const {account_id: account, observed_balance: observed, comment} = form.elements;
  setupAccountPicker(account);
  const submit = find("[type=submit]");
  const retry = find("[data-retry]");
  const alert = find("[role=alert]");
  const balance = find("[data-reconciliation-balance]");
  const difference = find("[data-reconciliation-difference]");
  const actions = find(".reconciliation-actions");
  const add = find("[data-reconciliation-add]");
  const choices = find("#reconciliation-actions");
  const transfer = find("[data-reconciliation-entry=transfer]");
  const funding = find("[data-reconciliation-funding]");
  const needed = find("[data-reconciliation-needed]");
  const pick = find("[data-reconciliation-pick]");
  const releases = find("#reconciliation-releases");
  const regular = find("[data-release-items]");
  const extra = find("[data-release-extra]");
  const protectedGroup = find("[data-release-protected]");
  const status = find("[data-release-status]");
  const negative = find("[data-reconciliation-overdraft]");
  const acceptance = negative.querySelector("input");
  const totals = find("[data-reconciliation-totals]");
  const icons = new Map([...document.querySelectorAll(".icon-choice")]
    .map(button => [button.dataset.icon, button.querySelector("svg")]));
  const colors = new Map([...document.querySelectorAll(".swatch input")]
    .map(input => [input.value, input.closest(".swatch")]));
  let draft;
  let generation = 0;
  let timer;
  let changed;

  const grouped = value => value.replace(/\B(?=(\d{3})+(?!\d))/g, " ");

  function amount(value) {
    const [whole, cents] = value.split(".");
    return grouped(whole) + (cents && cents !== "00" ? "," + cents : "");
  }

  function formatInput() {
    const raw = observed.value;
    if (raw.length > 32) return;
    const parts = raw.match(/^(-?[\d \u00a0\u202f]+)([.,]\d*)?$/);
    if (!parts) return;
    const compact = text => text.replace(/[ \u00a0\u202f]/g, "");
    const formatted = grouped(compact(parts[1])) + (parts[2] || "");
    if (formatted === raw) return;
    let remaining = compact(raw.slice(0, observed.selectionStart)).length;
    let caret = 0;
    while (remaining && caret < formatted.length) {
      if (formatted[caret++] !== " ") remaining--;
    }
    observed.value = formatted;
    observed.setSelectionRange(caret, caret);
  }

  function expand(open) {
    choices.hidden = !open;
    add.setAttribute("aria-expanded", String(open));
  }

  const rub = value => amount(value).replace("-", "−") + " ₽";
  const nonzero = value => value && !/^0(?:\.0+)?$/.test(value);

  function resetFunding() {
    acceptance.checked = false;
    negative.hidden = true;
    totals.open = false;
    funding.hidden = releases.hidden = true;
    pick.setAttribute("aria-expanded", "false");
    protectedGroup.open = false;
    protectedGroup.hidden = true;
    regular.replaceChildren();
    extra.replaceChildren();
    status.textContent = "";
  }

  function showFunding(data) {
    if (actions.hidden) return;
    const decrease = data.difference.startsWith("-");
    funding.hidden = false;
    find("[data-reconciliation-after]").textContent = rub(data.observed_balance);
    find("[data-free-label]").textContent = decrease ? "Из свободных средств" : "Не распределено";
    find("[data-reconciliation-free]").textContent = rub(decrease ? data.free_used : data.free_after);
    find("[data-reconciliation-allocate]").hidden = decrease || !data.can_allocate;
    const plan = data.review;
    negative.hidden = !data.overdraft;
    submit.disabled = Boolean(plan && !plan.ready) || (data.overdraft && !acceptance.checked);
    const rows = totals.querySelector("div");
    rows.replaceChildren();
    for (const item of data.funding) {
      const row = document.createElement("div");
      row.className = "funding-row";
      const values = document.createElement("b");
      values.textContent = rub(item.before) + " → " + rub(item.after);
      row.append(item.name, values);
      rows.append(row);
    }
    needed.parentElement.hidden = !plan;
    pick.hidden = !plan?.items.length || !releases.hidden;
    if (!plan) return;
    needed.textContent = rub(plan.remaining);
    needed.parentElement.classList.toggle("covered", plan.ready);
    status.textContent = plan.items.length ? "" : "Нет доступных конвертов. Проверьте операции.";
    // Keep the focused input and caret while refreshing the server projection.
    for (const item of plan.items) {
      const id = "reconciliation-envelope-" + item.id;
      let input = document.getElementById(id);
      if (!input) {
        const field = find("[data-release-template]").content.cloneNode(true);
        const label = field.querySelector("label");
        input = field.querySelector("input");
        input.id = label.htmlFor = id;
        input.dataset.releaseId = item.id;
        const kind = item.required ? " · обязательный" : item.reserve ? " · резервный" : "";
        label.textContent = item.name + kind + " · до " + rub(item.maximum);
        if (item.required || item.reserve) {
          protectedGroup.hidden = false;
          extra.append(field);
        } else regular.append(field);
      }
      const hint = input.closest(".field").querySelector("small");
      hint.hidden = !nonzero(item.amount);
      hint.textContent = "Останется " + rub(item.after);
    }
  }

  function renderDelta(value) {
    const zero = /^-?0(\.0+)?$/.test(value);
    const negative = value.startsWith("-");
    difference.textContent = (zero || negative ? "" : "+") + amount(value).replace("-", "−") + " ₽";
    difference.classList.toggle("negative", negative && !zero);
    actions.hidden = zero;
    find("[type=submit] svg").toggleAttribute("hidden", !zero);
    find("[type=submit] span").textContent = zero ? "Баланс верный" : "Сохранить корректировку";
    submit.disabled = false;
  }

  function feedback(errors = {}) {
    form.dispatchEvent(new CustomEvent("field-errors", {detail: errors}));
  }

  function report(message) {
    alert.textContent = message;
    alert.hidden = false;
    alert.focus();
  }

  function errors(items, focus) {
    const fields = {};
    for (const [name, messages] of Object.entries(items)) {
      if (form.elements.namedItem(name)) fields[name] = messages;
      else report(messages.map(item => item.message).join(" "));
    }
    if (Object.keys(fields).length) {
      feedback(fields);
      if (focus) find("[aria-invalid=true]").focus();
    }
  }

  function clear() {
    clearTimeout(timer);
    generation++;
    feedback();
    expand(false);
    retry.hidden = alert.hidden = true;
    retry.onclick = null;
  }

  function lock(busy, uncertain = false) {
    form.setAttribute("aria-busy", String(busy));
    for (const control of form.querySelectorAll("button,input:not([type=hidden]),select")) {
      control.disabled = busy || (uncertain && !control.matches("[data-retry],[data-close]"));
    }
    if (!busy && !uncertain) transfer.disabled = draft.accounts.length < 2;
  }

  function retryAction(message, action) {
    lock(false, true);
    report(message);
    retry.onclick = action;
    retry.hidden = false;
    retry.focus();
  }

  async function request(url, body) {
    const response = await fetch(url, {
      method: body ? "POST" : "GET", body, cache: "no-store", redirect: "error",
      headers: {"X-Requested-With": "XMLHttpRequest"}, signal: AbortSignal.timeout(15000),
    });
    if ([403, 404].includes(response.status)) return [response.status, {}];
    return [response.status, await response.json()];
  }

  function payload() {
    const data = new FormData(form);
    data.set("revision", draft.revision);
    if (actions.hidden) data.delete("comment");
    const amounts = {};
    for (const field of releases.querySelectorAll("[data-release-id]")) {
      const value = field.value.replace(/\s/g, "").replace(",", ".");
      if (nonzero(value)) amounts[field.dataset.releaseId] = value;
    }
    if (Object.keys(amounts).length) data.set("releases", JSON.stringify(amounts));
    return data;
  }

  function selectAccount(preserve) {
    clear();
    resetFunding();
    account.dataset.initialValue = account.value;
    const entry = draft.accounts.find(item => item.id === account.value);
    const holder = find(".expense-icon");
    const icon = icons.get(entry?.icon_id);
    holder.hidden = !icon;
    if (icon) {
      holder.replaceChildren(icon.cloneNode(true));
      holder.style.cssText = colors.get(entry.color_id)?.style.cssText || "";
    }
    const date = entry?.last_reconciled_date;
    find("[data-reconciliation-last]").textContent = !entry ? "" : date
      ? "Последняя сверка: " + date.split("-").reverse().join(".") : "Ещё не сверялся";
    if (!entry) {
      observed.value = comment.value = "";
      submit.disabled = observed.disabled = actions.hidden = true;
      balance.textContent = difference.textContent = "—";
      return report("Счёт недоступен. Выберите другой счёт.");
    }
    observed.disabled = false;
    balance.textContent = amount(entry.balance).replace("-", "−") + " ₽";
    if (preserve) return preview();
    comment.value = "";
    observed.value = observed.dataset.initialValue = amount(entry.balance);
    renderDelta("0");
  }

  function populate(data, id, preserve) {
    if (preserve && draft.revision !== data.revision) changed = true;
    draft = data;
    account.replaceChildren(...data.accounts.map(item => new Option(item.name, item.id)));
    account.value = id || data.accounts.find(item => item.is_default)?.id || data.accounts[0]?.id || "";
    lock(false);
    selectAccount(preserve);
  }

  async function load(id, preserve = false) {
    clear();
    lock(true);
    try {
      const [code, data] = await request(form.action);
      if (code !== 200) throw new Error();
      populate(data, id, preserve);
      if (!observed.disabled) {
        observed.focus();
        observed.select();
      }
    } catch {
      retryAction("Не удалось загрузить счета. Проверьте соединение.", () => load(id, preserve));
    }
  }

  function stale(data) {
    populate(data, account.value, true);
    if (account.value) report("Бюджет изменился. Проверьте обновлённый баланс и разницу.");
  }

  function preview(editingRelease = false) {
    clear();
    submit.disabled = true;
    if (editingRelease) {
      needed.textContent = "…";
      status.textContent = "";
      for (const hint of releases.querySelectorAll("small")) hint.hidden = true;
    } else {
      resetFunding();
      add.disabled = true;
      difference.textContent = "—";
    }
    if (!observed.value.trim()) return;
    const version = generation;
    timer = setTimeout(async () => {
      try {
        const [code, data] = await request(form.dataset.preview, payload());
        if (version !== generation) return;
        if (code === 409 && data.draft) return stale(data.draft);
        if (code === 404) return load(account.value, true);
        if (code === 422) {
          if (!editingRelease) return errors(data.errors, false);
          needed.textContent = "—";
          status.textContent = Object.values(data.errors).flat().map(item => item.message).join(" ");
          return;
        }
        if (code !== 200) throw new Error();
        add.disabled = false;
        renderDelta(data.difference);
        showFunding(data);
      } catch {
        if (version !== generation) return;
        report("Не удалось проверить баланс. Повторите расчёт.");
        retry.onclick = () => preview(editingRelease);
        retry.hidden = false;
      }
    }, 160);
  }

  async function save(body) {
    clear();
    lock(true);
    let code, data;
    try {
      [code, data] = await request(form.action, body);
      if (![201, 403, 404, 409, 422].includes(code)) throw new Error();
    } catch {
      // Only retry the original request until its outcome is known.
      changed = true;
      return retryAction("Не удалось подтвердить сохранение. Повторите отправку.", () => save(body));
    }
    if (code === 201) {
      history.replaceState({...history.state, reconciliationSaved: true}, "");
      location.reload();
      return;
    }
    lock(false);
    if (code === 403) report("Доступ истёк. Войдите снова и проверьте данные.");
    else if (code === 404) load(account.value, true);
    else if (data.draft) stale(data.draft);
    else errors(data.errors, true);
  }

  function open(id) {
    if (dialog.open) return;
    form.reset();
    resetFunding();
    changed = false;
    account.replaceChildren();
    account.dataset.initialValue = observed.dataset.initialValue = "";
    find(".expense-icon").hidden = actions.hidden = true;
    find("[data-reconciliation-last]").textContent = "";
    balance.textContent = difference.textContent = "—";
    dialog.showModal();
    load(id);
  }

  for (const trigger of document.querySelectorAll("[data-open-reconciliation]")) {
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.addEventListener("click", () => open(trigger.dataset.accountId));
  }
  document.addEventListener("reconcile-account", ({detail}) => open(detail.accountId));
  const requested = location.hash.match(/^#reconcile(?:-([1-9]\d*))?$/);
  if (requested) {
    history.replaceState(history.state, "", location.pathname + location.search);
    if (requested[1]) open(requested[1]);
    else document.querySelector("[data-open-reconciliation]")?.click();
  }
  dialog.addEventListener("close", event => {
    if (dialog.open) return event.stopImmediatePropagation();
    clear();
    draft = null;
    if (changed) location.reload();
  }, {capture: true});
  account.addEventListener("change", () => {
    const next = account.value;
    if (!account.dataset.initialValue || (!isEdited(observed) && !isEdited(comment))) {
      return selectAccount(false);
    }
    // Keep the draft bound to its original account until discard is confirmed.
    account.value = account.dataset.initialValue;
    confirmDiscard(() => {
      account.value = next;
      selectAccount(false);
    });
  });
  observed.addEventListener("input", event => {
    if (!event.isComposing) formatInput();
    preview();
  });
  add.addEventListener("click", () => expand(choices.hidden));
  pick.addEventListener("click", () => {
    pick.setAttribute("aria-expanded", "true");
    pick.hidden = true;
    releases.hidden = false;
    releases.querySelector("input, summary")?.focus();
  });
  releases.addEventListener("input", () => preview(true));
  acceptance.addEventListener("change", () => preview(true));
  for (const choice of choices.querySelectorAll("button")) {
    choice.addEventListener("click", () => {
      expand(false);
      add.focus();
      const detail = {type: choice.dataset.reconciliationEntry, accountId: account.value};
      document.dispatchEvent(new CustomEvent("reconciliation-entry", {detail}));
    });
  }
  document.addEventListener("reconciliation-return", ({detail}) => {
    if (!dialog.open) return;
    // Canceling entry can still leave an inline creation or an unacknowledged save.
    changed ||= detail.saved;
    load(account.value, true);
  });
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (submit.disabled) return;
    const body = payload();
    body.set("submission_key", draft.submission_key);
    body.set("adjust", actions.hidden ? "0" : "1");
    save(body);
  });
})();
