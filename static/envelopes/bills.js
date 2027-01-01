// Bill changes made in the envelope editor are a draft until the envelope is saved.
function setupEnvelopeBills({overview, details, editor, request, errorMessage, rub}) {
  const panel = details.querySelector(".bill-panel");
  const list = panel.querySelector(".bill-list");
  const trigger = editor.querySelector(".bill-trigger");
  const type = editor.querySelector('[name="envelope_type"]');
  const field = name => editor.querySelector("[name=" + name + "]");
  const allowed = value => ["required", "everyday", "discretionary"].includes(value);
  const day = iso => new Date(iso + "T12:00:00").toLocaleDateString("ru", {
    day: "numeric", month: "long", year: "numeric",
  });
  const monthly = "Ежемесячно";
  const once = "Не повторять";
  let current, edited, period, changeSet = [], serial = 0;
  let previousType;
  const node = (tag, text, cls) => {
    const item = document.createElement(tag);
    if (text) item.textContent = text;
    if (cls) item.className = cls;
    return item;
  };
  function button(text, fn, cls) {
    const control = node("button", text, cls);
    control.type = "button";
    control.onclick = fn;
    return control;
  }
  function line(label, value) {
    const row = node("div", "", "bill-line");
    row.append(node("span", label), node("b", value));
    return row;
  }
  async function send(command) {
    const body = new FormData();
    body.set("csrfmiddlewaretoken", field("csrfmiddlewaretoken").value);
    body.set("revision", overview.dataset.revision);
    body.set("command", JSON.stringify(command));
    const data = await request(overview.dataset.billManage, body);
    if (["keep", "links", "edit", "cancel", "delete_unused"].includes(command.action)) overview.dataset.revision = data.revision;
    return data;
  }
  async function load(params) {
    const body = new FormData();
    body.set("csrfmiddlewaretoken", field("csrfmiddlewaretoken").value);
    const data = await request(overview.dataset.billCatalogue + "?" + new URLSearchParams(params), body);
    if (data.revision !== overview.dataset.revision) {
      const error = new Error("Бюджет изменился. Обнови страницу.");
      error.fields = {};
      throw error;
    }
    return data;
  }

  function modal(title, content, action, accept, cancel = "Назад") {
    const dlg = node("dialog", "", "modal bill-dialog");
    dlg.setAttribute("aria-label", title);
    dlg.innerHTML = `<form><div class="modal-header"><h2 tabindex="-1"></h2>
      <button type="button" class="modal-close" aria-label="Закрыть">×</button></div>
      <div class="modal-body"><p class="feedback-error" role="alert" hidden></p></div>
      <div class="modal-footer"><button type="button" class="btn btn-secondary"></button>
      <button type="submit" class="btn"></button></div></form>`;
    const [close, back, submit] = dlg.querySelectorAll("button");
    const error = dlg.querySelector("[role=alert]");
    const heading = dlg.querySelector("h2");
    const body = dlg.querySelector(".modal-body");
    const footer = dlg.querySelector(".modal-footer");
    heading.textContent = title;
    submit.textContent = action;
    submit.hidden = !action;
    back.textContent = cancel;
    body.append(...content);
    let busy = false;
    function dismiss() {
      if (!busy) dlg.close();
    }
    close.onclick = back.onclick = dismiss;
    dlg.oncancel = e => { e.preventDefault(); dismiss(); };
    dlg.addEventListener("close", () => dlg.remove(), {once: true});
    function report(err) {
      error.textContent = errorMessage(err);
      error.hidden = false;
      body.scrollTop = 0;
    }
    async function run(fn) {
      if (busy) return;
      busy = true;
      error.hidden = true;
      const controls = [...dlg.querySelectorAll(":enabled")];
      controls.forEach(control => control.disabled = true);
      try {
        await fn();
      } catch (err) {
        report(err);
      } finally {
        controls.forEach(control => control.disabled = false);
        busy = false;
      }
    }
    dlg.onsubmit = e => {
      e.preventDefault();
      if (action) run(() => accept(dlg));
    };
    document.body.append(dlg);
    dlg.showModal();
    heading.focus();
    return {dlg, body, footer, submit, run, report, back, close};
  }

  function input(label, key, value = "") {
    const wrap = node("div", "", "field");
    const select = key === "frequency";
    const control = node(select ? "select" : "input");
    const title = node("label", label);
    title.htmlFor = control.id = "bill-" + key;
    control.required = true;
    if (select) control.append(new Option(once, "once"), new Option(monthly, "monthly"));
    if (key === "due_date") control.type = "date";
    if (key === "amount") control.inputMode = "decimal";
    if (key === "name") control.maxLength = 70;
    control.value = value;
    const frame = node("div", "", "control");
    frame.append(control);
    wrap.append(title, frame);
    return {wrap, control};
  }

  function createBill(name, today, done) {
    const fields = {
      name: input("Название платежа", "name"),
      amount: input("Сумма, ₽", "amount"),
      due_date: input("Дата платежа", "due_date", today),
      frequency: input("Повторять", "frequency", "once"),
    };
    const {dlg} = modal("Новый обязательный платёж", [
      fields.name.wrap, line("Конверт", name), fields.amount.wrap, fields.due_date.wrap, fields.frequency.wrap,
      node("small", "После создания платёж появится в списке. Подтверди выбор, чтобы сохранить связь."),
    ], "Создать", async () => {
      const draft = Object.fromEntries(Object.entries(fields).map(([k, f]) => [k, f.control.value]));
      const data = await send({action: "validate", new: draft});
      dlg.close();
      done(data.draft);
    }, "Отмена");
    fields.name.control.focus();
  }

  function keepOrDiscard(changes, done) {
    const keep = changes.filter(c => c.new).map(c => ({new: c.new, to: null}));
    if (!keep.length) return done();
    const ui = modal("Сохранить новые платежи?", [
      node("p", "Новые платежи можно сохранить без привязки к конверту."),
      ...keep.map(c => line(c.new.name, rub(c.new.amount))),
    ], "Сохранить", async dlg => {
      await send({action: "keep", changes: keep});
      dlg.close();
      done();
    });
    ui.footer.prepend(button("Не сохранять", () => {ui.dlg.close(); done();}, "btn btn-danger"));
  }

  function picker(inEditor) {
    const target = inEditor ? edited : current;
    const name = inEditor ? field("name").value.trim() || "Новый конверт" : current.name;
    const search = input("Найти платёж", "search");
    search.control.type = "search";
    search.control.required = false;
    const options = node("div");
    const total = node("strong");
    const selected = new Set(target?.bill_ids || []);
    const fresh = new Map();
    const existing = inEditor ? changeSet : [];
    for (const change of existing) {
      if (change.new) {
        const id = "new-" + fresh.size;
        fresh.set(id, change.new);
        if (change.to === "current") selected.add(id);
      } else if (change.to === "current") selected.add(change.id);
      else selected.delete(change.id);
    }
    let data, summaryVersion = 0;
    const add = button("＋ Создать платёж", () => createBill(name, data.today, draft => {
      const id = "new-" + fresh.size;
      fresh.set(id, draft);
      selected.add(id);
      search.control.value = "";
      render();
      count();
      options.querySelectorAll("input")[options.childElementCount - 1]?.focus();
    }));
    add.disabled = true;
    const ui = modal("Выбрать платежи", [search.wrap, options, total, add], "Выбрать", async () => {
      const changes = [];
      for (const item of data.schedules) {
        const was = Boolean(target && item.owner === target.id);
        if (selected.has(item.id) === was) continue;
        changes.push({id: item.id, from: item.owner, to: was ? null : "current"});
      }
      for (const [id, draft] of fresh) changes.push({new: draft, to: selected.has(id) ? "current" : null});
      const finish = async () => {
        if (inEditor) {
          changeSet = changes;
          updateTrigger();
        } else {
          const result = await send({action: "links", changes, envelope: target.id});
          current.bill_ids = result.bill_ids;
          current.delete_hint = result.delete_hint;
          current.can_delete = !result.delete_hint;
          show(current, period);
        }
        ui.dlg.close();
      };
      const warnings = [];
      for (const c of changes) {
        if (c.new && c.to === null) warnings.push("«" + c.new.name + "» будет сохранён без привязки.");
        if (!c.id || !c.from) continue;
        const bill = data.schedules.find(b => b.id === c.id);
        warnings.push("«" + bill.name + "»" + (c.to ? " перейдёт из «" + data.targets[c.from] +
          "» в «" + name + "»." : " больше не будет связан с «" + name + "»."));
      }
      if (!warnings.length) return finish();
      modal(changes.some(c => c.from && c.to) ? "Сменить конверт?" : "Отвязать платёж?", [
        ...warnings.map(text => node("strong", text)),
        node("p", "История оплат сохранится. Деньги между конвертами не переместятся."),
      ], "Подтвердить", async dlg => {await finish(); dlg.close();});
    }, "Отмена");
    ui.submit.disabled = true;
    function cancel() {
      keepOrDiscard([...fresh.values()].slice(existing.filter(c => c.new).length).map(draft => ({new: draft})), () => ui.dlg.close());
    }
    ui.back.onclick = ui.close.onclick = cancel;
    ui.dlg.oncancel = e => {e.preventDefault(); if (!ui.back.disabled) cancel();};
    async function count() {
      ui.submit.textContent = "Выбрать (" + selected.size + ")";
      const version = ++summaryVersion;
      total.textContent = "";
      if (!selected.size) return;
      try {
        const data = await send({action: "summary", ids: [...selected].filter(id => !fresh.has(id)),
          drafts: [...selected].filter(id => fresh.has(id)).map(id => fresh.get(id))});
        if (version === summaryVersion) total.textContent =
          "В месяц " + rub(data.monthly) + " · Разовые " + rub(data.once);
      } catch (err) {
        if (version === summaryVersion) ui.report(err);
      }
    }
    function render() {
      options.replaceChildren();
      const query = search.control.value.toLocaleLowerCase("ru").trim();
      const rows = [...data.schedules, ...[...fresh].map(([id, draft]) => ({id, ...draft, date: draft.due_date}))];
      for (const item of rows) {
        if (!item.name.toLocaleLowerCase("ru").includes(query)) continue;
        const label = node("label", "", "choice bill-option");
        const check = node("input");
        check.type = "checkbox";
        check.checked = selected.has(item.id);
        check.onchange = () => {
          if (check.checked) selected.add(item.id);
          else selected.delete(item.id);
          count();
        };
        const description = node("span", item.name);
        description.append(node("small", (item.ended ? "Завершён" : item.frequency === "monthly" ? monthly :
          day(item.date)) + (item.owner ? " · " + data.targets[item.owner] : "")));
        label.append(check, description, node("b", rub(item.amount)));
        options.append(label);
      }
      if (!options.children.length) options.append(node("small", "Платежи не найдены"));
    }
    load({}).then(result => {
      data = result;
      render();
      count();
      ui.submit.disabled = add.disabled = false;
      search.control.oninput = render;
      search.control.focus();
    }).catch(ui.report);
  }

  function updateTrigger() {
    const selected = new Set(edited?.bill_ids || []);
    changeSet.forEach((c, i) => {
      if (c.to === "current") selected.add(c.id || "new-" + i);
      else selected.delete(c.id);
    });
    trigger.hidden = !allowed(type.value);
    trigger.textContent = "Связанные платежи (" + selected.size + ") ›";
    trigger.value = changeSet.length ? JSON.stringify(changeSet) : "";
  }
  function begin(previous) {
    edited = previous;
    previousType = type.value;
    changeSet = [];
    updateTrigger();
    trigger.dataset.initialValue = "";
  }
  trigger.onclick = () => picker(true);
  function ready() {
    return allowed(type.value) || (!changeSet.some(c => c.to === "current") &&
      (edited?.bill_ids || []).every(id => changeSet.some(c => c.id === id)));
  }
  type.addEventListener("change", () => {
    if (ready()) {
      previousType = type.value;
      updateTrigger();
      return;
    }
    const proposed = type.value;
    type.value = previousType;
    type.dispatchEvent(new Event("input", {bubbles: true}));
    const target = node("select");
    target.setAttribute("aria-label", "Новый конверт");
    target.append(new Option("Отвязать платежи", ""));
    const frame = node("div", "", "control");
    frame.append(target);
    const ui = modal("Изменить тип конверта?", [
      node("p", "К этому типу нельзя привязать платежи. Перенеси их в другой конверт или отвяжи. Деньги останутся на месте."), frame,
    ], "Продолжить", dlg => {
      const to = target.value || null;
      changeSet = [...(edited?.bill_ids || []).map(id => ({id, from: edited.id, to})),
        ...changeSet.filter(c => c.new).map(c => ({new: c.new, to}))];
      type.value = previousType = proposed;
      type.dispatchEvent(new Event("input", {bubbles: true}));
      updateTrigger();
      dlg.close();
    });
    ui.submit.disabled = true;
    load({}).then(data => {
      for (const [id, name] of Object.entries(data.targets)) {
        if (id !== edited?.id) target.append(new Option("Перенести в «" + name + "»", id));
      }
      ui.submit.disabled = false;
    }).catch(ui.report);
  });
  editor.addEventListener("close", () => {
    if (changeSet.some(c => c.new)) keepOrDiscard(changeSet, () => {changeSet = [];});
  });
  panel.querySelector("[data-bill-add]").onclick = () => picker(false);
  panel.querySelector("[data-bill-prev]").onclick = e => show(current, e.currentTarget.value);
  panel.querySelector("[data-bill-next]").onclick = e => show(current, e.currentTarget.value);

  async function show(envelope, month) {
    current = envelope;
    const stamp = ++serial;
    panel.hidden = !allowed(envelope.envelope_type);
    if (panel.hidden) return;
    const prev = panel.querySelector("[data-bill-prev]");
    const next = panel.querySelector("[data-bill-next]");
    prev.disabled = next.disabled = true;
    list.textContent = "Загружаем платежи…";
    panel.querySelector(".bill-month strong").textContent = "";
    try {
      const data = await load({envelope: envelope.id, ...(month ? {month} : {})});
      if (stamp !== serial) return;
      period = data.month;
      panel.querySelector(".bill-month strong").textContent = data.month_label;
      prev.value = data.previous_month || "";
      next.value = data.next_month || "";
      prev.disabled = !prev.value;
      next.disabled = !next.value;
      list.replaceChildren();
      if (!data.bills.length) {
        list.append(node("small", "Платежей пока нет. Добавь новый или выбери существующий."));
        return;
      }
      list.append(line("Осталось оплатить", rub(data.due)));
      for (const item of data.bills) {
        const title = node("span", item.name + " ›");
        title.append(node("small", day(item.date) + (item.late ? " · Просрочен" : "")));
        if (item.history.length) title.append(node("small", "Оплачено " + rub(item.paid) + " из " + rub(item.amount)));
        const entry = node("div", "", "bill-entry");
        const open = button("", () => detail(item), "bill-name");
        const outstanding = Number(item.remaining) > 0;
        open.append(title, node("b", outstanding ? rub(item.remaining) : "Закрыт"));
        entry.append(open);
        if (outstanding) {
          entry.append(node("small", "Покрыто " + rub(item.covered) + " · Не хватает " + rub(item.gap)),
            payment(item));
        }
        list.append(entry);
      }
    } catch (err) {
      list.replaceChildren(node("p", errorMessage(err)), button("Повторить", () => show(envelope, month)));
    }
  }

  function payment(item, primary = false) {
    const pay = node("a", item.history.length ? "Доплатить" : "Оплатить", primary ? "btn" : "btn btn-secondary");
    pay.href = current.expense_url + "&occurrence=" + item.id;
    return pay;
  }

  function detail(item) {
    const breakdown = node("section", "", "bill-breakdown");
    const history = node("section", "", "bill-history");
    const due = line("Осталось оплатить", rub(item.remaining));
    due.classList.add("bill-due");
    breakdown.append(line("Сумма платежа", rub(item.amount)), line("Оплачено", rub(item.paid)),
      due, line("Покрыто", rub(item.covered)), line("Не хватает", rub(item.gap)));
    history.append(node("strong", "История оплат"),
      ...item.history.map(h => line(day(h.date), rub(h.amount))));
    if (!item.history.length) history.append(node("small", "Оплат пока нет"));
    const when = line("Дата платежа", day(item.date) + (item.late ? " · Просрочен" : ""));
    if (item.late) when.classList.add("bill-late");
    const ui = modal(item.name, [when, breakdown, history], null, null, "Закрыть");
    ui.dlg.classList.add("bill-detail");
    const icon = node("span", "", "bill-icon");
    icon.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 5v16l4-2 4 2 4-2 4 2V3l-4 2-4-2-4 2-4-2v2Z M8 10h8M8 14h5"/></svg>';
    ui.dlg.querySelector(".modal-header").prepend(icon);
    ui.dlg.querySelector("h2").append(node("small", current.name + " · " + (item.frequency === "monthly" ? monthly : "Разовый")));
    if (!Number(item.remaining)) return;
    const menu = node("div", "", "bill-buttons");
    menu.hidden = true;
    const edit = button("Редактировать", () => {
      menu.hidden = !menu.hidden;
      edit.setAttribute("aria-expanded", String(!menu.hidden));
      if (!menu.hidden) menu.querySelector("button").focus();
    }, "btn btn-secondary");
    edit.setAttribute("aria-expanded", "false");
    menu.append(node("strong", "Что изменить?"));
    for (const [key, label] of Object.entries({name: "Название", amount: "Сумму",
      due_date: "Дату платежа", frequency: "Периодичность"})) {
      menu.append(button(label, () => revise(item, key, ui.dlg)));
    }
    ui.body.append(menu);
    ui.footer.replaceChildren(button("Отменить платёж", () => revise(item, "cancel", ui.dlg),
      "btn btn-danger"), edit, payment(item, true));
  }

  function revise(item, key, parent) {
    const cancel = key === "cancel";
    const repeating = item.frequency === "monthly";
    const labels = {name: "Название", amount: "Сумма, ₽", due_date: "Дата платежа", frequency: "Повторять"};
    const value = key === "due_date" ? item.date : key === "frequency" ? (repeating ? "once" : "monthly") : item[key];
    const change = cancel ? null : input(labels[key], key, value);
    const fields = [line(item.name, day(item.date))];
    if (change) fields.push(change.wrap);
    const series = node("input");
    if (repeating && key !== "frequency") {
      const frame = node("fieldset", "", "bill-scope");
      frame.append(node("legend", cancel ? "Какие платежи отменить?" : "К каким платежам применить изменения?"));
      for (const radio of [node("input"), series]) {
        const label = node("label", "", "choice");
        radio.name = "scope";
        radio.type = "radio";
        radio.value = radio === series ? "series" : "one";
        radio.checked = radio !== series;
        const copy = radio === series
          ? (cancel ? "Этот и все последующие" : "К этому и всем последующим")
          : (cancel ? "Только этот платёж" : "Только к этому платежу");
        label.append(radio, node("span", copy));
        frame.append(label);
      }
      frame.onchange = () => {if (!cancel) refresh();};
      fields.push(frame);
      if (!cancel) fields.push(node("small", "Индивидуальные изменения следующих платежей сохранятся."));
    }
    if (cancel) fields.push(node("p", item.history.length ?
      "Платёж закроется на сумму " + rub(item.paid) + ". Доплачивать " + rub(item.remaining) + " не придётся." :
      "Платёж исчезнет из обязательств. Деньги останутся в конверте."));
    if (key === "frequency") fields.push(node("small", repeating ?
      "Остановка повторения сохранит этот платёж и отменит последующие неоплаченные." :
      "Следующие платежи появятся каждый месяц."));
    const preview = node("div", "", "bill-preview");
    fields.push(preview);
    function command(action) {
      return {id: item.id, action, field: key, value: change?.control.value,
        series: key === "frequency" || series.checked};
    }
    const ui = modal(cancel ? "Отменить платёж?" : "Изменить платёж", fields, cancel ? "Отменить платёж" : "Сохранить",
      async dlg => {
        await send(command(cancel ? "cancel" : "edit"));
        dlg.close();
        parent.close();
        show(current, period);
      });
    if (cancel) {
      ui.submit.classList.add("btn-delete");
      if (!item.history.length) {
        const label = repeating ? "Удалить ошибочную серию" : "Удалить ошибочный платёж";
        ui.body.append(button(label, () => {
          const warning = repeating
            ? "Исчезнут все даты этой серии, включая предыдущие. Отменить удаление нельзя."
            : "Платёж исчезнет из списка. Отменить удаление нельзя.";
          const confirm = modal(label + "?", [node("strong", item.name), node("p", warning),
            node("small", "Удаление доступно только без истории оплат и отмен.")],
          "Удалить", async dlg => {
            await send({action:"delete_unused", id:item.id, confirmed:true});
            dlg.close();
            ui.dlg.close();
            parent.close();
            show(current, period);
          });
          confirm.submit.classList.add("btn-delete");
        }, "btn btn-danger"));
      }
      return;
    }
    let revision = 0;
    async function refresh() {
      const version = ++revision;
      preview.replaceChildren();
      ui.submit.disabled = true;
      if (!change.control.value.trim()) return;
      try {
        const data = await send(command("preview"));
        if (version !== revision || !ui.dlg.open) return;
        ui.body.querySelector("[role=alert]").hidden = true;
        preview.append(node("strong", "После изменения"));
        for (const b of data.preview) {
          preview.append(line(day(b.date) + " · " + b.name + (b.individual ? " · Индивидуально" : ""), rub(b.amount)));
        }
        ui.submit.disabled = false;
      } catch (err) {
        if (version === revision) ui.report(err);
      }
    }
    change.control.oninput = refresh;
    refresh();
  }
  return {show, begin, ready, changes: () => changeSet};
}
