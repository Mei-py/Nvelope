// History belongs to the open details dialog. The overview keeps its own month.
function setupEnvelopeHistory(details, request, rub) {
  const find = selector => details.querySelector(selector);
  const month = find(".month");
  const output = month.querySelector("output");
  const previous = find("[data-previous]");
  const next = find("[data-next]");
  const initial = {
    month: month.dataset.month, month_label: output.value,
    previous_month: previous.dataset.previous, next_month: next.dataset.next,
  };
  const trigger = find('[aria-controls="envelope-history-filters"]');
  const dialog = document.getElementById(trigger.getAttribute("aria-controls"));
  const type = dialog.querySelector("[name=type]");
  const subcategory = dialog.querySelector("[name=subcategory]");
  const types = new Map([...type.options].map(option => [option.value, option.textContent]));
  const summary = find("[data-month-subcategories]");
  const results = find("[data-history-results]");
  const list = find(".envelope-movements");
  const empty = find(".envelope-empty");
  const title = empty.querySelector("strong");
  const hint = empty.querySelector("p");
  const retry = find("[data-retry]");
  const emptyTitle = title.textContent;
  const emptyHint = hint.textContent;
  const day = new Intl.DateTimeFormat("ru", {day: "numeric", month: "short"});
  let envelope, period, filters, controller;

  function setPeriod(data) {
    period = data;
    output.value = data.month_label;
    const active = document.activeElement;
    previous.disabled = !data.previous_month;
    next.disabled = !data.next_month;
    if (active === previous && previous.disabled) next.focus({preventScroll: true});
    if (active === next && next.disabled) previous.focus({preventScroll: true});
  }

  function message(text, description = "", failed = false) {
    list.hidden = true;
    empty.hidden = false;
    title.textContent = text;
    hint.textContent = description;
    hint.hidden = !description;
    retry.hidden = !failed;
  }

  function row(name, info, amount, opening = false) {
    const item = document.createElement("li");
    const label = document.createElement("strong");
    label.textContent = name;
    const meta = document.createElement("small");
    meta.textContent = info;
    label.append(meta);
    const value = document.createElement("b");
    const negative = amount.startsWith("-");
    const sign = negative ? "−" : opening ? "" : "+";
    value.textContent = sign + rub(amount.replace(/^-/, ""));
    if (!opening) value.className = negative ? "outflow" : "inflow";
    item.append(label, value);
    return item;
  }

  function splitRow(entry, date) {
    const split = entry.split;
    const outgoing = entry.amount.startsWith("-");
    const title = outgoing ? entry.title : "Из «" + split.source + "»";
    const action = outgoing && split.archive ? "Архивация" : types.get(entry.type);
    const item = row(title, [date, split.time, action].join(" · "), entry.amount);
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.append(...item.children);
    const lines = document.createElement("div");
    function add(label, amount) {
      const line = document.createElement("div");
      const value = document.createElement("b");
      value.textContent = rub(amount);
      line.append(label, value);
      lines.append(line);
    }
    add("Всего из «" + split.source + "»", split.total);
    for (const leg of split.destinations) add("В «" + leg.name + "»", leg.amount);
    if (Number(split.release) > 0) add("В свободные средства", split.release);
    if (split.comment) {
      const note = document.createElement("small");
      note.textContent = split.comment;
      lines.append(note);
    }
    details.append(summary, lines);
    item.append(details);
    return item;
  }

  function render(data, filtered) {
    const items = data.movements.map(entry => {
      const date = day.format(new Date(entry.date + "T12:00:00"));
      if (entry.split) return splitRow(entry, date);
      return row(entry.title, date + " · " + types.get(entry.type), entry.amount);
    });
    if (data.opening_balance !== null) {
      const first = day.format(new Date(data.month + "-01T12:00:00"));
      items.push(row("На начало месяца", first, data.opening_balance, true));
    }
    list.replaceChildren(...items);
    if (items.length) {
      empty.hidden = true;
      list.hidden = false;
    } else if (filtered) {
      message("По этим фильтрам движений нет", "Измените или сбросьте фильтры.");
    } else {
      message(emptyTitle, emptyHint);
    }
    summary.hidden = !data.subcategories.length && !summary.querySelector("[data-child-add]");
    summary.querySelector("ul").hidden = !data.subcategories.length;
    find("[data-spent-label]").hidden = !data.subcategories.length;
    summary.style.cssText = find(".envelope-icon").style.cssText;
    find("[data-spent-label]").textContent = "Потрачено за " + data.month_name;
    summary.querySelector("ul").replaceChildren(...data.subcategories.map(child => {
      const item = subcategoryRow(child, "li");
      const amount = document.createElement("b");
      amount.textContent = rub(child.spent);
      item.append(amount);
      return item;
    }));
    setPeriod(data);
    if (!envelope.target_amount) {
      find("[data-secondary-label]").textContent = "Потрачено за " + data.month_name;
      find("[data-secondary-value]").textContent = rub(data.spent);
    }
  }

  async function load(selected) {
    controller?.abort();
    controller = new AbortController();
    const {signal} = controller;
    const params = new URLSearchParams({month: selected});
    if (filters.type) params.set("type", filters.type);
    if (filters.subcategory) params.set("subcategory", filters.subcategory);
    const filtered = Boolean(filters.type || filters.subcategory);
    trigger.classList.toggle("is-active", filtered);
    trigger.setAttribute("aria-description", filtered ? "Фильтры применены" : "");
    results.setAttribute("aria-busy", "true");
    try {
      const data = await request(envelope.history_url + "?" + params, null, signal);
      if (signal.aborted || !details.open) return;
      if (document.activeElement === retry) trigger.focus({preventScroll: true});
      render(data, filtered);
    } catch (error) {
      if (signal.aborted || !details.open) return;
      const description = error.cause === 404 ? "Обновите страницу." : "Проверьте соединение и повторите попытку.";
      message("Не удалось загрузить историю", description, true);
      retry.onclick = () => {
        if (results.getAttribute("aria-busy") !== "true") load(selected);
      };
    } finally {
      if (!signal.aborted) results.setAttribute("aria-busy", "false");
    }
  }

  previous.addEventListener("click", () => load(period.previous_month));
  next.addEventListener("click", () => load(period.next_month));
  trigger.addEventListener("click", () => {
    type.value = filters.type || "";
    subcategory.value = filters.subcategory || "";
    dialog.showModal();
    dialog.querySelector(".modal-body").scrollTop = 0;
  });
  function apply(values) {
    filters = values;
    dialog.close();
    load(period.month);
  }
  dialog.addEventListener("submit", event => {
    event.preventDefault();
    apply({type: type.value, subcategory: subcategory.value});
  });
  dialog.querySelector("[data-reset]").addEventListener("click", () => apply({}));
  details.addEventListener("close", () => {
    if (!details.open) controller?.abort();
  });

  return (current, refresh = false) => {
    envelope = current;
    if (!refresh) {
      summary.hidden = !summary.querySelector("[data-child-add]");
      summary.querySelector("ul").hidden = true;
      find("[data-spent-label]").hidden = true;
    }
    subcategory.replaceChildren(subcategory.options[0], ...current.subcategories.map(child =>
      new Option(child.name + (child.archived ? " · В архиве" : ""), child.id)));
    subcategory.disabled = !current.subcategories.length;
    if (refresh) return load(period.month);
    filters = {};
    setPeriod(initial);
    message("Загружаем историю…");
    load(initial.month);
  };
}
