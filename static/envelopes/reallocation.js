// The server owns the projection and signs the exact split before confirmation.
function setupReallocation(overview, cards, openLifecycle) {
  const get = id => document.getElementById("move-" + id);
  const dialog = document.getElementById("reallocation");
  const form = dialog.querySelector("form");
  const picker = get("picker");
  const save = get("save");
  const icons = new Map(cards.map(card => [card.dataset.envelopeCard, card.querySelector(".envelope-icon")]));
  const money = n => (n / 100).toLocaleString("ru-RU", {
    minimumFractionDigits: n % 100 ? 2 : 0,
  }) + " ₽";
  const values = () => [...get("rows").children];
  const field = row => row.querySelector("input");
  let session, source, choices, links, archive, reviewing, preview;
  let controller, timer, committing = false;

  function element(tag, text = "", style = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = style;
    return node;
  }

  function pair(label, value) {
    const row = element("div", "", "move-pair");
    row.append(element("span", label), element("b", value));
    return row;
  }

  function text(id, value) {
    get(id).hidden = !value;
    get(id).textContent = value || "";
  }

  async function post(url, data, signal) {
    const body = new FormData();
    body.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
    for (const [k,v] of Object.entries(data)) body.set(k, v);
    const response = await fetch(url, {
      method: "POST", body, redirect: "error", headers: {"X-Requested-With": "XMLHttpRequest"},
      signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error, {cause: response.status});
    return result;
  }

  function fail(error) {
    text("error", error.cause && error.message || "Не удалось получить ответ. Проверь соединение и повтори попытку.");
  }

  function icon(id) {
    // Share gradient definitions with the existing card instead of duplicating SVG IDs.
    const copy = icons.get(id)?.cloneNode(true);
    if (copy) {
      copy.querySelector("defs")?.remove();
      return copy;
    }
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(svg.namespaceURI, "use");
    use.setAttribute("href", "#accounts");
    svg.append(use);
    return svg;
  }

  function describe(button, choice, arrow = false) {
    button.classList.add("move-item");
    button.replaceChildren();
    if (choice) {
      button.append(icon(choice.id), element("span", choice.name), element("b", money(choice.balance)));
    } else button.append("Выбери конверт");
    if (arrow) {
      const chevron = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      chevron.setAttribute("aria-hidden", "true");
      const use = document.createElementNS(chevron.namespaceURI, "use");
      use.setAttribute("href", "#env-down");
      chevron.append(use);
      button.append(chevron);
    }
  }

  function choose(origin, row) {
    const used = new Set(values().map(item => item.dataset.moveRow));
    const groups = new Map();
    for (const choice of choices.values()) {
      if (choice === source || used.has(choice.id)) continue;
      if (origin && (choice.balance <= 0 || choice.id === "free")) continue;
      if (!groups.has(choice.group)) groups.set(choice.group, []);
      groups.get(choice.group).push(choice);
    }
    get("pick-title").textContent = origin ? "Откуда взять деньги" : "Куда направить деньги";
    const search = get("search");
    search.value = "";
    search.oninput = () => {
      const options = get("options");
      options.replaceChildren();
      for (const [group, items] of groups) {
        const matches = items.filter(item => item.name.toLowerCase().includes(search.value.trim().toLowerCase()));
        if (group && matches.length) options.append(element("strong", group));
        for (const item of matches) {
          const button = element("button", "", "link-trigger");
          button.type = "button";
          button.dataset.id = item.id;
          describe(button, item);
          button.onclick = () => {
            picker.close();
            if (origin) {
              setSource(item);
              get("add").focus();
            } else addRow(item, row);
            refresh();
          };
          options.append(button);
        }
      }
      if (!options.children.length) options.textContent = "Нет подходящих конвертов";
    };
    search.oninput();
    picker.showModal();
    picker.querySelector(".modal-body").scrollTop = 0;
  }
  picker.querySelector("form").onsubmit = event => {
    event.preventDefault();
    get("options").querySelector("button")?.click();
  };
  get("source").onclick = () => choose(true);
  get("add").onclick = () => choose(false);

  function cents(input) {
    const raw = input.value.replace(/\s/g,"").replace(",",".");
    if (!raw) return 0;
    return /^\d{1,10}(\.\d{1,2})?$/.test(raw) ? Math.round(Number(raw)*100) : NaN;
  }

  function addRow(item, existing) {
    const row = existing || get("row").content.firstElementChild.cloneNode(true);
    row.dataset.moveRow = item.id;
    describe(row.firstElementChild, item, true);
    row.firstElementChild.onclick = () => choose(false, row);
    const input = field(row);
    input.setAttribute("aria-label", "Сумма · " + item.name);
    input.oninput = () => refresh(true);
    input.onblur = () => {
      const value = cents(input);
      if (value > 0) input.value = money(value).slice(0, -2);
    };
    const fill = row.querySelector(".move-link");
    fill.setAttribute("aria-label", "Вся сумма · " + item.name);
    fill.onclick = () => {
      // Only a draft shortcut. The backend recalculates and validates every amount.
      const other = values().filter(line => line !== row).reduce((n,line) => n + cents(field(line)), 0);
      if (!Number.isFinite(other)) return values().find(line => isNaN(cents(field(line))))?.querySelector("input").focus();
      input.value = money(Math.max(0, source.balance - other)).slice(0, -2);
      refresh();
    };
    const remove = row.querySelector(".move-remove");
    remove.setAttribute("aria-label", "Убрать · " + item.name);
    remove.onclick = () => {
      row.remove();
      refresh();
      get("add").focus();
    };
    if (!existing) get("rows").append(row);
    input.focus();
    input.select();
  }

  function setSource(item) {
    source = item;
    links = archive ? session.schedules.filter(bill => bill.envelope_id === item.id) : [];
    describe(get("source"), item, !archive);
    get("source").disabled = archive;
    get("add").disabled = !source;
    get("from").textContent = archive ?
      (links.length ? "Шаг 1 из 2 · Распредели весь остаток" : "Распредели весь остаток") : "Откуда";
    if (archive) renderSchedules();
    get("bills").hidden = !source?.has_bills || archive;
  }

  function renderSchedules() {
    get("schedules").replaceChildren();
    for (const bill of links) {
      const row = element("div", "", "move-assignment");
      const label = element("label", bill.name);
      const select = element("select");
      select.dataset.schedule = bill.id;
      label.htmlFor = select.id = "move-schedule-" + bill.id;
      let due = bill.due_date ? money(bill.outstanding) : "Следующие платежи";
      if (bill.paid) due = "оплачено " + money(bill.paid) + " из " + money(bill.amount) +
        ", осталось " + money(bill.outstanding);
      label.append(element("small", [bill.due_date, due].filter(Boolean).join(" · ")));
      select.add(new Option("Выбери конверт", "", true, true));
      select.options[0].disabled = true;
      for (const item of choices.values()) {
        if (item !== source && item.can_link) select.add(new Option(item.name, item.id));
      }
      select.add(new Option("Без привязки", "none"));
      select.onchange = () => refresh();
      const wrapper = element("div", "", "field");
      const control = element("div", "", "control");
      control.append(select);
      wrapper.append(control);
      row.append(label, wrapper);
      get("schedules").append(row);
    }
  }

  function renderReport(result) {
    const report = get("report");
    report.replaceChildren();
    for (const heading of ["Остатки", "Сейчас", "", "Будет"]) report.append(element("span", heading, "move-head"));
    function compare(name, before, after, id, problem = false) {
      const label = element("div", "", "move-item");
      if (id) label.append(icon(id));
      label.append(element("span", name));
      const cls = after < 0 || problem && after ? "move-negative" : after > before && !problem ? "move-change" : "";
      report.append(label, element("span", money(before)), element("span", "→"), element("b", money(after), cls));
    }
    for (const id of [source.id, ...values().map(row => row.dataset.moveRow)]) {
      if (id === "free") continue;
      const item = choices.get(id);
      compare(item.name, item.balance, result.after[id] ?? item.balance, id);
      if (item.progress != null && result.progress?.[id] != null) {
        report.append(element("small", "Прогресс цели"), element("small", item.progress + "%"),
          element("span", "→"), element("small", result.progress[id] + "%"));
      }
    }
    compare("Свободно", session.free, result.free, "free");
    if (session.deficit || result.deficit) compare("Дефицит конвертов", session.deficit, result.deficit, null, true);
    if (session.gap || result.gap) compare("Нехватка в бюджете", session.gap, result.gap, null, true);
    report.hidden = reviewing;
  }

  function renderBills(result) {
    get("bills").hidden = (!result.has_bills && !result.needs_ack) || archive && links.length && !reviewing;
    if (get("bills").hidden) return;
    text("through", result.through ? "До " + result.through + " включительно" : "Выбери дату");
    const pending = reviewing && [...get("schedules").querySelectorAll("select")].some(select => !select.value);
    if (pending || !result.through) return;
    const coverage = !result.outstanding || result.shortfall_total ? "" : " На все платежи хватает денег.";
    text("safe", archive ? "К оплате за период — " + money(result.outstanding) + "." + coverage :
      "Без ущерба для платежей можно взять " + money(result.safe) + ".");
    if (result.shortfalls.length) {
      const warning = get("shortfalls");
      warning.hidden = false;
      const title = archive ? "Не покрыто из конвертов" : "На платежи не хватит";
      warning.replaceChildren(element("strong", title + " " + money(result.shortfall_total)));
      for (const bill of result.shortfalls) {
        const name = bill.name + " · " + bill.date + (bill.unlinked ? " · без привязки" : "");
        warning.append(pair(name, money(bill.amount)));
      }
      get("accept").hidden = !result.needs_ack;
      get("ack-label").textContent = archive ? "Продолжить, несмотря на нехватку" :
        "Перераспределить, несмотря на нехватку";
    }
  }

  function enableSave() {
    const filled = values().every(row => cents(field(row)) > 0);
    if (archive && links.length && !reviewing) {
      save.disabled = !filled || preview?.remaining !== 0;
    } else {
      save.disabled = !filled || !preview?.complete || !preview.token ||
        (preview.needs_ack && !get("ack").checked);
    }
  }

  function render(result) {
    preview = result;
    text("error", result.error);
    text("effect", result.effect);
    const remaining = archive && result.remaining > 0;
    get("label").textContent = remaining ? "Осталось перенести" : archive ? "К переносу" : "Всего к перераспределению";
    get("total").textContent = money(remaining ? result.remaining : result.total);
    renderReport(result);
    renderBills(result);
    enableSave();
  }

  function refresh(debounce = false) {
    clearTimeout(timer);
    controller.abort();
    controller = new AbortController();
    const {signal} = controller;
    preview = null;
    save.disabled = true;
    get("ack").checked = false;
    get("accept").hidden = get("shortfalls").hidden = true;
    get("custom").hidden = get("period").value !== "custom";
    get("end").disabled = get("custom").hidden || get("bills").hidden;
    for (const id of ["error", "effect", "safe", "through"]) text(id, "");
    get("total").textContent = "—";
    get("add").disabled = !source || values().length >= choices.size - 1;
    if (!source) return;
    const data = {revision: session.revision, key: session.key, source: source.id, comment: get("comment").value};
    if (archive) data.archive = "1";
    if (source.has_bills) {
      data.period = get("period").value;
      if (data.period === "custom") data.end = get("end").value;
    }
    let invalid = false;
    for (const row of values()) {
      const input = field(row);
      const n = cents(input);
      const bad = !Number.isFinite(n) || !!input.value.trim() && !n;
      invalid ||= bad;
      input.setAttribute("aria-invalid", String(bad));
      const id = row.dataset.moveRow;
      data[id === "free" ? "release" : "amount_" + id] = input.value.replace(/\s/g,"").replace(",", ".");
    }
    if (invalid) {
      get("report").hidden = true;
      return text("error", "Укажи положительную сумму с точностью до копеек.");
    }
    if (reviewing) {
      for (const select of get("schedules").querySelectorAll("select")) {
        if (select.value) data["link_" + select.dataset.schedule] = select.value;
      }
    }
    async function requestPreview() {
      try {
        const result = await post(dialog.dataset.preview, data, signal);
        if (!signal.aborted && dialog.open) render(result);
      } catch (error) {
        if (signal.aborted) return;
        get("report").hidden = true;
        fail(error);
      }
    }
    if (debounce) timer = setTimeout(requestPreview, 180);
    else requestPreview();
  }

  function stage(review) {
    reviewing = review;
    const next = archive && links.length && !review;
    get("title").textContent = review ? "Архивировать «" + source.name + "»?" :
      archive ? "Перенести остаток" : "Перераспределить средства";
    get("main").hidden = get("summary").hidden = get("note").hidden = review;
    get("report").hidden = true;
    get("links").hidden = !review;
    get("bills").hidden = !source?.has_bills || !!next;
    get("archive-note").hidden = !archive || !!next;
    get("back").textContent = review && source.balance ? "Назад" : "Отмена";
    save.textContent = next ? "К платежам" : archive ? "В архив" : "Перераспределить";
    if (review) {
      get("step").textContent = source.balance ? "Шаг 2 из 2 · Проверь перенос" : "Проверь перенос платежей";
      get("breakdown").replaceChildren(pair("Остаток " + source.name, money(source.balance) + " → 0 ₽"));
      for (const row of values()) {
        const item = choices.get(row.dataset.moveRow);
        get("breakdown").append(pair(item.id === "free" ? "В свободные средства" : "В «" + item.name + "»",
          money(cents(field(row)))));
      }
    }
    form.querySelector(".modal-body").scrollTop = form.scrollTop = 0;
    form.querySelector(".modal-close").focus({preventScroll: true});
    refresh();
  }

  get("back").onclick = () => {
    if (reviewing && source?.balance) stage(false);
    else dismiss(dialog);
  };
  get("ack").onchange = enableSave;
  get("period").onchange = () => refresh();
  get("end").onchange = () => refresh();
  get("comment").oninput = () => refresh(true);

  // The dialog stays open during confirmation, including Escape and backdrop clicks.
  for (const type of ["click", "cancel"]) {
    dialog.addEventListener(type, event => {
      if (!committing) return;
      event.preventDefault();
      event.stopImmediatePropagation();
    }, true);
  }
  dialog.onclose = () => {
    if (!dialog.open) {
      clearTimeout(timer);
      controller.abort();
    }
  };
  form.onsubmit = async event => {
    event.preventDefault();
    if (committing || save.disabled || !preview) return;
    if (archive && links.length && !reviewing) return stage(true);
    committing = true;
    form.setAttribute("aria-busy", "true");
    form.inert = true;
    save.disabled = true;
    try {
      const body = {token: preview.token};
      if (get("ack").checked) body.ack = "1";
      const result = await post(dialog.dataset.confirm, body, controller.signal);
      if (!result.ok) throw new Error();
      window.location.reload();
    } catch (error) {
      committing = false;
      form.inert = false;
      form.removeAttribute("aria-busy");
      fail(error);
      if (!error.cause) enableSave();
    }
  };

  return async (record = null, isArchive = false, dirty = false) => {
    if (dialog.open) return;
    form.reset();
    archive = isArchive;
    reviewing = false;
    preview = source = null;
    get("rows").replaceChildren();
    get("schedules").replaceChildren();
    get("title").textContent = archive ? "В архив?" : "Перераспределить средства";
    get("back").textContent = "Отмена";
    get("label").textContent = "Всего к перераспределению";
    save.textContent = archive ? "В архив" : "Перераспределить";
    save.disabled = true;
    for (const id of ["error","report","links","main","bills","summary","note","archive-note"]) get(id).hidden = true;
    get("dirty").hidden = !dirty;
    get("loading").hidden = false;
    controller = new AbortController();
    const {signal} = controller;
    dialog.showModal();
    try {
      session = await post(dialog.dataset.start, {}, signal);
      if (!dialog.open || signal.aborted) return;
      if (session.revision !== overview.dataset.revision) {
        return text("error", "Бюджет изменился. Обнови страницу.");
      }
      choices = new Map(session.envelopes.map(item => [item.id, item]));
      choices.set("free", {id: "free", name: "Свободные средства", balance: session.free});
      const selected = record && choices.get(String(record.envelope.id));
      if (record && !selected) return text("error", "Конверт недоступен. Обнови страницу.");
      if (archive && (selected.balance < 0 || !selected.balance && !selected.has_bills)) {
        dialog.close();
        return openLifecycle("archive", record.envelope.lifecycle_url, record.card, dirty);
      }
      get("period").replaceChildren(...session.periods.map(([id,label]) =>
        new Option(label, id, id === session.period, id === session.period)));
      get("period").dataset.initialValue = session.period;
      get("end").min = session.today;
      get("loading").hidden = true;
      setSource(selected);
      stage(archive && !source.balance);
    } catch (error) {
      if (!signal.aborted) fail(error);
    } finally {
      if (!signal.aborted) get("loading").hidden = true;
    }
  };
}
