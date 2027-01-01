(() => {
  const dialog = document.getElementById("transfer-dialog");
  if (!dialog?.showModal) return;

  if (history.state?.transferSaved) {
    const state = {...history.state};
    delete state.transferSaved;
    history.replaceState(state, "");
    document.addEventListener("DOMContentLoaded", () => notifySuccess("Перевод сохранён"));
  }

  const form = dialog.querySelector("form");
  const find = selector => form.querySelector(selector);
  const {source_id: source, destination_id: destination, effective_date: day, effective_time: hour,
    amount, has_fee: hasFee, fee, fee_envelope_id: feeSource} = form.elements;
  setupAccountPicker(source);
  setupAccountPicker(destination);
  const swap = find("[data-swap]");
  const funding = find("[data-transfer-funding]");
  const { panel, showSettings } = setupMovementSettings(form);
  const submit = find("[type=submit]");
  const retry = find("[data-retry]");
  const error = find("#transfer-error");
  const warning = find(".expense-warning");
  const icons = new Map([...document.querySelectorAll(".icon-choice")]
    .map(button => [button.dataset.icon, button.querySelector("svg")]));
  const colors = new Map([...document.querySelectorAll(".swatch input")]
    .map(input => [input.value, input.closest(".swatch")]));
  let draft;
  let reviewing = false;
  let incomeChanged = false;
  let timer;
  let generation = 0;
  let confirmation;
  let feeDraft = "";

  const grouped = (value, separator = " ") => value.replace(/\B(?=(\d{3})+(?!\d))/g, separator);

  // Keep the caret after the same digits when group separators move.
  function groupInput(field) {
    const raw = field.value;
    // Leave oversized input intact for server validation. Grouping long pastes is expensive.
    if (raw.length > 32) return;
    const parts = raw.match(/^([\d \u00a0\u202f]+)([.,]\d*)?$/);
    if (!parts) return;
    const compact = text => text.replace(/[ \u00a0\u202f]/g, "");
    const formatted = grouped(compact(parts[1])) + (parts[2] || "");
    if (formatted === raw) return;
    let remaining = compact(raw.slice(0, field.selectionStart)).length;
    let caret = 0;
    while (remaining && caret < formatted.length) {
      if (formatted[caret++] !== " ") remaining--;
    }
    field.value = formatted;
    field.setSelectionRange(caret, caret);
  }

  for (const field of [amount, fee]) {
    field.addEventListener("beforeinput", event => {
      const position = field.selectionStart;
      if (field.selectionEnd !== position) return;
      if (event.inputType === "deleteContentForward" && field.value[position] === " ") {
        field.setSelectionRange(position + 1, position + 1);
      }
    });
    field.addEventListener("input", event => {
      if (!event.isComposing) groupInput(field);
    });
  }

  function money(element, value) {
    const [whole, fraction] = value?.split(".") || [];
    const digits = (fraction || "").padEnd(2, "0");
    const cents = digits === "00" ? "" : "," + digits;
    // Narrow table cells may break between thousands. Keep kopecks and ₽ together.
    const separator = element.matches("td") ? " " : " ";
    element.textContent = whole
      ? grouped(whole.replace("-", "−"), separator) + cents + " ₽"
      : "—";
    element.classList.toggle("negative", whole?.startsWith("-") || false);
  }

  function accountRow(field, row) {
    const entry = draft.accounts.find(item => item.id === field.value);
    const label = field.closest("label");
    const holder = label.querySelector(".expense-icon");
    const icon = icons.get(entry?.icon_id);
    holder.hidden = !icon;
    if (icon) {
      holder.replaceChildren(icon.cloneNode(true));
      holder.style.cssText = colors.get(entry.color_id)?.style.cssText || "";
    }
    const balance = label.querySelector("strong");
    balance.hidden = !entry;
    money(balance, entry?.balance);
    row.querySelector("[data-name]").textContent = entry?.name || "—";
    money(row.querySelector("[data-current]"), entry?.balance);
    money(row.querySelector("[data-projected]"), amount.value ? null : entry?.balance);
    return entry?.opening_date || "";
  }

  function render() {
    const start = accountRow(source, find("[data-source]"));
    const end = accountRow(destination, find("[data-destination]"));
    day.min = start > end ? start : end;
    money(find("[data-total]"), null);
    funding.replaceChildren();
    for (const option of destination.options) {
      option.disabled = !option.value || option.value === source.value;
    }
    swap.disabled = !source.value || !destination.value;
    submit.disabled = draft.accounts.length < 2 || (hasFee.checked && feeSource.selectedIndex < 0);
    fee.disabled = !hasFee.checked;
    feeSource.disabled = !hasFee.checked;
    find("[data-fee-source]").hidden = !hasFee.checked;
  }

  function showPreview(data) {
    for (const role of ["source", "destination"]) {
      money(find("[data-" + role + "] [data-current]"), data[role].current_balance);
      money(find("[data-" + role + "] [data-projected]"), data[role].projected_balance);
    }
    money(find("[data-total]"), data.total_debit);
    funding.replaceChildren();
    for (const balance of data.funding || []) {
      const row = funding.insertRow();
      const name = document.createElement("th");
      name.scope = "row";
      const compact = {
        "Средства в бюджете": "Бюджет",
        "Не распределено": "Свободно",
      }[balance.name];
      if (compact) {
        const full = document.createElement("span");
        full.textContent = balance.name;
        const short = document.createElement("span");
        short.className = "transfer-compact-label";
        short.textContent = compact;
        name.setAttribute("aria-label", balance.name);
        name.append(full, short);
      } else {
        name.textContent = balance.name;
      }
      row.append(name);
      for (const phase of ["before", "after"]) {
        const cell = row.insertCell();
        cell.dataset[phase] = "";
        money(cell, balance[phase]);
      }
    }
  }

  function feedback(errors = {}) {
    form.dispatchEvent(new CustomEvent("field-errors", {detail: errors}));
  }

  function clear() {
    clearTimeout(timer);
    generation++;
    feedback();
    warning.hidden = retry.hidden = error.hidden = true;
    retry.onclick = null;
    confirmation = null;
  }

  function report(message) {
    error.textContent = message;
    error.hidden = false;
    error.focus();
  }

  function showErrors(errors) {
    const known = {};
    for (const [key, items] of Object.entries(errors)) {
      const field = form.elements.namedItem(key);
      if (field) {
        if (panel.contains(field)) showSettings(true);
        known[key] = items;
      } else report(items.map(item => item.message).join(" "));
    }
    if (Object.keys(known).length) {
      feedback(known);
      find("[aria-invalid=true]").focus();
    }
  }

  function lock(busy, uncertain = false) {
    form.setAttribute("aria-busy", String(busy));
    for (const control of form.querySelectorAll("button,input,select")) {
      control.disabled = busy || (uncertain && !control.matches("[data-retry],[data-close]"));
    }
    if (!busy && !uncertain) render();
  }

  function retryAction(message, action) {
    // When the outcome is unknown, only the original request may be resent.
    lock(false, true);
    retry.onclick = action;
    retry.hidden = false;
    report(message);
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
    const body = new FormData(form);
    body.set("submission_key", draft.submission_key);
    body.set("revision", draft.revision);
    return body;
  }

  function populate(data, from, to) {
    draft = data;
    if (data.submission_key) {
      for (const trigger of document.querySelectorAll("[data-open-transfer]")) {
        trigger.disabled = data.accounts.length < 2;
      }
    }
    day.max = data.effective_date;
    const previous = feeSource.selectedIndex < 0 ? null : feeSource.value;
    feeSource.replaceChildren(new Option("Свободные средства", ""),
      ...(data.fee_envelopes || []).map(item => {
        const balance = document.createElement("span");
        money(balance, item.balance);
        return new Option(item.name + " · " + balance.textContent, item.id);
      }));
    // A stale envelope must never silently become a charge to free funds.
    if (previous === null) feeSource.selectedIndex = -1;
    else feeSource.value = previous;
    for (const field of [source, destination]) {
      const prompt = new Option("Выберите счёт", "");
      prompt.disabled = true;
      prompt.hidden = true;
      field.replaceChildren(prompt, ...data.accounts.map(item => new Option(item.name, item.id)));
    }
    source.value = data.accounts.some(item => item.id === from) ? from : "";
    destination.value = data.accounts.some(item => item.id === to) ? to : "";
    render();
  }

  function stale(data) {
    populate(data, source.value, destination.value);
    changed();
    report(hasFee.checked && feeSource.selectedIndex < 0
      ? "Конверт недоступен. Выберите другой источник комиссии."
      : "Бюджет изменился. Проверьте обновлённые счета и остатки перед сохранением.");
  }

  function changed() {
    clear();
    render();
    if (!source.value || !destination.value || !amount.value || !day.value || !hour.value ||
        (hasFee.checked && (!fee.value || feeSource.selectedIndex < 0))) return;
    const version = generation;
    timer = setTimeout(async () => {
      try {
        const [code, data] = await request(form.dataset.preview, payload());
        if (version !== generation) return;
        if (code === 200) showPreview(data);
        if (code === 409 && data.draft) stale(data.draft);
      } catch {
        // Leave unverified balances blank. Saving recalculates both on the server.
      }
    }, 180);
  }

  async function load(sourceId, preserve = false, afterIncome = false) {
    clear();
    lock(true);
    let data;
    try {
      const [code, response] = await request(form.action);
      if (code !== 200) throw new Error();
      data = response;
    } catch {
      return retryAction("Не удалось загрузить счета. Проверьте соединение.", () => load(sourceId, preserve, afterIncome));
    }
    if (preserve) {
      populate(data, source.value, destination.value);
      lock(false);
      changed();
      if (afterIncome && source.value && destination.value) return amount.focus();
      return report(hasFee.checked && feeSource.selectedIndex < 0
        ? "Конверт недоступен. Выберите другой источник комиссии."
        : "Счёт недоступен. Проверьте обновлённый список.");
    }
    form.reset();
    day.value = data.effective_date;
    hour.value = data.effective_time;
    const from = sourceId || data.accounts[0]?.id || "";
    const to = data.accounts.length === 2 ? data.accounts.find(item => item.id !== from).id : "";
    populate(data, from, to);
    lock(false);
    for (const field of [source, destination, day, hour]) field.dataset.initialValue = field.value;
    if (data.accounts.length < 2) return report("Для перевода нужны два активных счёта.");
    amount.focus();
  }

  async function save(body) {
    clear();
    lock(true);
    let code, data;
    try {
      [code, data] = await request(form.action, body);
      if (![201, 403, 404, 409, 422].includes(code)) throw new Error();
    } catch {
      return retryAction("Не удалось подтвердить сохранение. Повторите отправку.", () => save(body));
    }
    if (code === 201) {
      if (!reviewing) offerBalanceCheck(data.reconcile_accounts, !document.getElementById("history-form"));
      if (reviewing || document.getElementById("history-form")) {
        lock(false);
        document.dispatchEvent(new CustomEvent("movement-saved", {detail: "transfer"}));
        dialog.close();
        notifySuccess("Перевод сохранён");
        return;
      }
      history.replaceState({...history.state, transferSaved: true}, "");
      location.reload();
      return;
    }
    lock(false);
    if (code === 403) report("Доступ истёк. Войдите снова и проверьте данные.");
    else if (code === 404) load(null, true);
    else if (data.draft) stale(data.draft);
    else if (data.confirmation) {
      confirmation = data.confirmation;
      showPreview(data);
      const notice = warning.querySelector("p");
      const messages = [];
      if (data.required_fee) messages.push("Комиссия уменьшит остаток в обязательном конверте. Подтвердите списание.");
      if (data.overdraft || !data.required_fee) {
        messages.push("После перевода на счёте «" + source.selectedOptions[0].text + "» будет " +
          find("[data-source] [data-projected]").textContent +
          ". Подтвердите, что перевод уже выполнен.");
      }
      warning.querySelector("[data-create=income]").hidden = data.required_fee && !data.overdraft;
      notice.textContent = messages.join(" ");
      warning.hidden = false;
      submit.disabled = true;
      notice.focus();
      warning.scrollIntoView({block: "nearest"});
    } else if (data.errors) showErrors(data.errors);
  }

  function openTransfer(sourceId, fromReview = false) {
    reviewing = fromReview;
    incomeChanged = false;
    feeDraft = "";
    showSettings(false);
    form.reset();
    populate({accounts: [], effective_date: ""}, "", "");
    for (const field of [source, destination, day, hour]) field.dataset.initialValue = "";
    dialog.showModal();
    load(sourceId);
  }
  for (const trigger of document.querySelectorAll("[data-open-transfer]")) {
    trigger.addEventListener("click", () => openTransfer(trigger.dataset.sourceId));
  }
  dialog.addEventListener("open-for-reconciliation", ({detail}) => {
    openTransfer(detail.accountId, true);
  });
  dialog.addEventListener("close", event => {
    // A previous close event can arrive after reopening. Skip its shared form reset.
    if (dialog.open) return event.stopImmediatePropagation();
    clear();
    draft = null;
    if (incomeChanged && !reviewing && document.getElementById("reconciliation-dialog")) location.reload();
  }, {capture: true});
  find("[data-create=income]").addEventListener("click", async () => {
    if (!confirmation) return;
    lock(true);
    try {
      const [code, data] = await request(document.getElementById("income-form").action);
      if (code !== 200) throw new Error();
      lock(false);
      if (data.revision !== draft.revision) return load(null, true);
      clear();
      document.dispatchEvent(new CustomEvent("income:missing", {detail: {
        draft: data, revision: data.revision, accountId: source.value, date: day.value,
        done() {
          incomeChanged = true;
          load(null, true, true);
        },
      }}));
      document.getElementById("income-dialog").addEventListener("close", () => {
        if (form.getAttribute("aria-busy") !== "true") {
          changed();
          amount.focus();
        }
      }, {once: true});
    } catch {
      lock(false);
      changed();
      report("Не удалось открыть доход. Проверьте соединение и повторите сохранение перевода.");
    }
  });
  form.addEventListener("input", event => {
    if (event.target === hasFee) {
      if (!hasFee.checked) feeDraft = fee.value;
      fee.value = hasFee.checked ? feeDraft : "";
    }
    if (event.target === source && (source.value === destination.value || draft.accounts.length === 2)) {
      destination.value = draft.accounts.length === 2
        ? draft.accounts.find(item => item.id !== source.value).id : "";
    }
    changed();
  });
  swap.addEventListener("click", () => {
    [source.value, destination.value] = [destination.value, source.value];
    changed();
  });
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!submit.disabled) save(payload());
  });
  find("[data-confirm]").addEventListener("click", () => {
    if (!confirmation) return;
    const body = payload();
    body.set("confirmation", confirmation);
    save(body);
  });
})();
