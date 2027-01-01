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

// Expense and correction pickers edit drafts. Independent settlement commits on save.
function writeCoverage(body, selection) {
  for (const key of ["coverage", "use_free", "defer_coverage", "confirm_required"]) body.delete(key);
  body.set("contributions", JSON.stringify(selection.amounts));
  if (selection.acknowledged) body.set("confirm_required", "1");
}

function openCoveragePicker({plan, name, amount, url, payload, apply, acknowledged, settle}) {
  const dialog = document.getElementById("coverage-dialog");
  if (dialog.open || !plan?.items.length) return;
  const find = selector => dialog.querySelector(selector);
  const {formatMoney, money, setIcon} = expenseDisplay();
  const returning = plan.mode === "return";
  const extra = find("[data-other-sources]");
  const submit = find("[type=submit]");
  const later = find("[data-later]");
  const retry = find("[data-retry]");
  const alert = find("[role=alert]");
  const warning = find("[data-required-warning]");
  const consent = find("[data-acknowledge]");
  const inputs = new Map();
  const active = value => Boolean(value && !/^0(?:\.0+)?$/.test(value));
  const decimal = value => active(value) ? value.replace(".", ",") : "";
  let generation = 0;
  let timer;

  find("h2").textContent = returning ? "Вернуть средства" : "Покрыть дефицит";
  find("[data-coverage-name]").textContent = name || plan.name;
  find("[data-limit-label]").textContent = returning ? "Нужно вернуть" : "Нужно покрыть";
  find("[data-sources-title]").textContent = returning ? "Куда вернуть" : "Источники покрытия";
  find("[data-available-label]").textContent = returning ? "Можно вернуть" : "Доступно";
  find("[data-amount-label]").textContent = returning ? "Вернуть" : "Покрыть";
  find("[data-covered-label]").textContent = returning ? "Вернётся" : "Покрывается";
  find("[data-remaining-label]").textContent = returning ? "Осталось вернуть" : "Осталось покрыть";
  find("[data-suggest]").textContent = returning ? "По умолчанию" : "Предложить распределение";
  money(find("[data-limit]"), plan.limit);
  money(find("[data-balance]"), plan.before);
  const purchase = find("[data-purchase-amount]");
  if (purchase) purchase.parentElement.hidden = Boolean(settle);
  const hint = find("[data-settle-hint]");
  if (hint) hint.hidden = !settle;
  const expenseHint = find("[data-expense-hint]");
  if (expenseHint) expenseHint.hidden = Boolean(settle);
  find(".expense-funding").setAttribute("aria-label", settle ? "Дефицит" : "Расход");
  if (!settle) money(find("[data-purchase-amount]"), amount.replace(/\s/g, "").replace(",", "."));
  consent.checked = Boolean(acknowledged);
  extra.hidden = alert.hidden = retry.hidden = true;
  extra.open = false;
  later.hidden = returning || Boolean(settle);
  const regular = find("[data-sources]");
  const protectedItems = find("[data-protected-sources]");
  regular.replaceChildren();
  protectedItems.replaceChildren();
  for (const item of plan.items) {
    const row = find("[data-source-row]").content.cloneNode(true);
    const input = row.querySelector("input");
    const icon = row.querySelector(".expense-icon");
    const result = row.querySelector("[data-result]");
    const protectedSource = !returning && (item.required || item.reserve || item.savings);
    row.querySelector("label").htmlFor = input.id = "coverage-source-" + item.id;
    input.dataset.sourceId = item.id;
    input.value = decimal(item.amount);
    const type = item.required ? "обязательный" : item.reserve ? "резервный" : item.savings ? "накопительный" : "";
    row.querySelector("[data-caption]").textContent = type ? item.name + " · " + type : item.name;
    const description = row.querySelector(".source-amounts");
    description.id = input.id + "-amounts";
    input.setAttribute("aria-describedby", description.id);
    row.querySelector("[data-source-label]").textContent = find("[data-available-label]").textContent;
    money(row.querySelector("[data-maximum]"), returning ? item.maximum : item.before);
    if (item.icon_id) setIcon(icon, item);
    else icon.hidden = true;
    if (protectedSource) {
      extra.hidden = false;
      if (input.value) extra.open = true;
    }
    inputs.set(item.id, {input, result, protectedSource});
    (protectedSource ? protectedItems : regular).append(row);
  }
  if (!regular.childElementCount) extra.open = true;

  function selection() {
    const amounts = {};
    for (const [id, {input}] of inputs) {
      const value = input.value.replace(/\s/g, "").replace(",", ".");
      if (active(value)) amounts[id] = value;
    }
    return {amounts, acknowledged: consent.checked};
  }

  function show(projection) {
    money(find("[data-covered]"), projection.total);
    money(find("[data-remaining]"), projection.remaining);
    money(find("[data-after]"), projection.after);
    warning.hidden = returning || !projection.items.some(item => item.required && active(item.amount));
    for (const item of projection.items) {
      const {result} = inputs.get(item.id);
      result.textContent = active(item.amount) ? "Будет " + formatMoney(item.after) : "";
    }
    submit.disabled = !projection.ready || !active(projection.total);
  }

  function error(message, canRetry) {
    alert.textContent = message;
    alert.hidden = false;
    retry.hidden = !canRetry;
    alert.scrollIntoView({block: "nearest"});
  }

  function project() {
    clearTimeout(timer);
    const current = ++generation;
    submit.disabled = true;
    alert.hidden = retry.hidden = true;
    for (const {result} of inputs.values()) result.textContent = "";
    for (const el of dialog.querySelectorAll(".coverage-totals b")) el.textContent = "…";
    const chosen = selection();
    if (returning && !Object.keys(chosen.amounts).length) {
      warning.hidden = true;
      money(find("[data-covered]"), "0");
      money(find("[data-remaining]"), plan.limit);
      money(find("[data-after]"), null);
      return;
    }
    timer = setTimeout(async () => {
      const body = payload();
      writeCoverage(body, chosen);
      try {
        const response = await fetch(url, {
          method: "POST", body, redirect: "error", signal: AbortSignal.timeout(15000),
        });
        const data = await response.json();
        if (generation !== current || !dialog.open) return;
        const next = data.funding?.sources || data.sources;
        if (!response.ok || !next) {
          const message = data.error || Object.values(data.errors || {})[0]?.[0]?.message;
          error(message || "Проверьте данные расхода и выберите источники заново.", false);
          return;
        }
        show(next);
      } catch {
        if (generation === current && dialog.open) error("Не удалось проверить суммы.", true);
      }
    }, 160);
  }

  find("form").oninput = event => {
    if (event.target !== consent) {
      consent.checked = false;
      warning.hidden = true;
    }
    project();
  };
  find("[data-suggest]").onclick = () => {
    consent.checked = false;
    warning.hidden = true;
    for (const item of plan.items) {
      const {input, protectedSource} = inputs.get(item.id);
      input.value = decimal(item.suggested);
      if (input.value && protectedSource) extra.open = true;
    }
    project();
  };
  retry.onclick = project;
  later.onclick = () => {
    dialog.close();
    apply(null);
  };
  find("form").onsubmit = async event => {
    event.preventDefault();
    if (submit.disabled || !dialog.open) return;
    const chosen = selection();
    if (settle) {
      submit.disabled = true;
      const form = find("form");
      form.inert = true;
      const block = event => {
        event.preventDefault();
        event.stopImmediatePropagation();
      };
      dialog.addEventListener("cancel", block, true);
      dialog.addEventListener("click", block, true);
      try {
        const message = await settle(chosen);
        if (!message) return location.reload();
        error(message, false);
      } catch {
        error("Не удалось проверить сохранение. Обнови страницу и проверь остаток.", false);
      } finally {
        form.inert = false;
        dialog.removeEventListener("cancel", block, true);
        dialog.removeEventListener("click", block, true);
      }
      find("[data-close]").focus({preventScroll: true});
      return;
    }
    dialog.close();
    apply(chosen);
  };
  dialog.onclose = () => {
    if (dialog.open) return;
    generation++;
    clearTimeout(timer);
    regular.replaceChildren();
    protectedItems.replaceChildren();
    find("form").oninput = find("form").onsubmit = null;
    find("[data-suggest]").onclick = later.onclick = retry.onclick = dialog.onclose = null;
  };
  show(plan);
  find(".modal-body").scrollTop = 0;
  dialog.showModal();
  find("[data-suggest]").focus();
}
