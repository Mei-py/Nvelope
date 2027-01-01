// Purpose selection stays local to the purchase draft until the server posts it.
function setupExpenseEnvelope(form, { money, formatMoney, setIcon, changed, refresh, draftPayload }) {
  const find = selector => form.querySelector(selector);
  const trigger = find("[data-choice]");
  const picker = find("#expense-picker, #correction-picker");
  const correction = find("[data-purpose-value]");
  const search = picker.querySelector("input");
  const results = picker.querySelector(".expense-results");
  const create = find("[data-create-envelope]");
  const summary = find("[data-funding]");
  const useFree = find("[data-use-free]");
  const deferCoverage = find("[data-defer-coverage]");
  const chooseSources = find("[data-open-coverage]");
  let plan;
  let contributions;
  const review = find("[data-review-funds]");
  const preview = find(".expense-preview");
  const url = new URL(location.href);
  let requested = url.searchParams.get("expense_envelope");
  const bills = correction ? null : setupBillPayments(form, changed, formatMoney, url.searchParams.get("occurrence"));
  let envelopes = [];
  let selected;
  let child;
  let pending;
  const addChild = find("[data-add-child]");
  const childBox = find("[data-child-draft]");
  const childName = find("[data-child-name]");
  const childIcon = find("[data-child-draft] .icon-picker input");
  const childApply = find("[data-child-apply]");
  const childError = find("[data-child-error]");
  let showPicker;
  let reviewing = false;
  let canSave = false;
  let canUseFree = false;

  function content(button, item, name, subtitle) {
    const icon = document.createElement("span");
    icon.className = "expense-icon";
    setIcon(icon, item);
    const text = document.createElement("span");
    text.textContent = name;
    const hint = document.createElement("small");
    hint.textContent = subtitle;
    text.append(hint);
    button.replaceChildren(icon, text);
    return hint;
  }

  function row(envelope, sub) {
    const button = document.createElement("button");
    button.type = "button";
    if (sub) button.className = "expense-child";
    const hint = content(button, sub ? {...envelope, icon_id: sub.icon_id} : envelope,
      (sub || envelope).name, sub ? envelope.name : "Новый конверт");
    if (!sub && envelope !== pending) money(hint, envelope.balance);
    if ((sub || envelope).archived) hint.append(" · Архив");
    button.setAttribute("aria-pressed", String(selected === envelope && child === sub));
    button.addEventListener("click", () => {
      selected = envelope;
      child = sub;
      renderChoice();
      trigger.focus({ preventScroll: true });
      changed?.();
    });
    return button;
  }

  function filter() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    const items = [];
    for (const envelope of pending ? [pending, ...envelopes] : envelopes) {
      const match = envelope.name.toLocaleLowerCase("ru").includes(query);
      if (match && (!envelope.archived || envelope.selected)) items.push(row(envelope));
      for (const sub of envelope.subcategories || []) {
        if (match || sub.name.toLocaleLowerCase("ru").includes(query)) items.push(row(envelope, sub));
      }
    }
    results.replaceChildren(...items);
    results.scrollTop = 0;
    find(".entry-empty").hidden = items.length > 0;
  }

  function renderChoice() {
    if (showPicker) {
      if (trigger.getAttribute("aria-expanded") === "true") showPicker(false, true);
    } else {
      picker.hidden = Boolean(selected);
    }
    trigger.hidden = !selected;
    if (preview) preview.hidden = !selected;
    trigger.setAttribute("aria-expanded", String(!selected));
    search.value = "";
    if (create) create.textContent = pending ? "Изменить новый конверт" : "＋ Создать конверт";
    if (correction) {
      const current = child || selected;
      correction.value = current.value;
      trigger.value = current.value;
      content(trigger, child ? {...selected, icon_id: child.icon_id} : selected,
        selected.name, (child?.name || "Без категории") + (current.archived ? " · Архив" : ""));
      return;
    }
    const draftChild = child && !child.id;
    addChild.hidden = !selected || Boolean(child?.id);
    addChild.textContent = draftChild ? "Изменить категорию" : "＋ Добавить категорию";
    trigger.value = selected ? (selected.id || "draft") + "/" +
      (draftChild ? JSON.stringify(child) : child?.id || "") : "";
    if (!selected) return filter();
    let subtitle = child?.name || "Без категории";
    if (!child && selected === pending) {
      const types = document.querySelector("#envelope-editor [name=envelope_type]").options;
      const label = Array.from(types).find(option => option.value === pending.envelope_type)?.text;
      subtitle = label ? "Новый конверт · " + label : "Новый конверт";
    }
    content(trigger, child ? {...selected, icon_id: child.icon_id} : selected, selected.name, subtitle);
  }

  function populate(data, reset, initial) {
    envelopes = data.envelopes || [];
    if (reset) {
      closeChild();
      pending = child = undefined;
      selected = initial ? envelopes.find(entry => entry.id === requested) : undefined;
      requested = null;
    } else if (selected && selected !== pending) {
      selected = envelopes.find(entry => entry.id === selected.id);
      if (!selected) {
        child = undefined;
        closeChild();
      } else if (child?.id) {
        child = selected?.subcategories.find(entry => entry.id === child.id);
        // A missing child must never silently become a purchase on the parent.
        if (!child) selected = undefined;
      }
    }
    bills.populate(data, selected, reset, initial);
    renderChoice();
    if (reset) trigger.dataset.initialValue = trigger.value;
    invalidate();
  }

  function payload(body) {
    bills.payload(body);
    const coverage = body.get("coverage");
    body.delete("coverage");
    if (coverage === "now") body.set("use_free", "1");
    if (coverage === "later") body.set("defer_coverage", "1");
    if (contributions) writeCoverage(body, contributions);
    if (pending && selected === pending) body.set("new_envelope", JSON.stringify(pending));
    else if (selected) body.set("envelope_id", selected.id);
    body.delete(childIcon.name);
    if (child?.id) body.set("subcategory_id", child.id);
    else if (child) body.set("new_subcategory", JSON.stringify(child));
  }

  function disableSave(disabled) {
    canSave = !disabled;
    for (const button of form.querySelectorAll("[type=submit]")) button.disabled = disabled || !childBox.hidden;
  }

  function invalidate(field) {
    bills.render(selected, field);
    const {amount, account_id, effective_date, effective_time} = form.elements;
    plan = null;
    chooseSources.disabled = true;
    if (!field || [amount, account_id, effective_date, effective_time].includes(field)) {
      useFree.checked = deferCoverage.checked = false;
      contributions = null;
      summary.hidden = true;
    }
    if (field === useFree || field === deferCoverage) contributions = null;
    disableSave(true);
    preview.querySelector("h3").textContent = selected ? "«" + selected.name + "» после покупки" : "";
    money(find("[data-current]"), selected?.balance);
    money(find("[data-projected]"), null);
    find("[data-funding-hint]").hidden = true;
  }

  function nonzero(value) {
    return Boolean(value && !/^0(?:\.0+)?$/.test(value));
  }

  function project(funding, payment) {
    bills.project(payment);
    if (!funding || !selected || !childBox.hidden) return;
    money(find("[data-current]"), funding.balance);
    money(find("[data-projected]"), funding.after);
    disableSave(!funding.can_save);

    const need = nonzero(funding.needed);
    const gap = nonzero(funding.gap_after);
    const automatic = !contributions && selected === pending && nonzero(funding.addition) && !nonzero(funding.missing);
    const offer = need && !automatic;
    plan = funding.sources;
    chooseSources.disabled = false;
    chooseSources.hidden = !plan?.items.length;
    chooseSources.textContent = contributions ? "Изменить распределение" : "Выбрать источники";
    canUseFree = offer && !funding.blocked && nonzero(funding.free);
    summary.hidden = !need && !gap;
    summary.classList.toggle("funding-warning", gap || funding.after.startsWith("-"));
    find(".coverage-pick").hidden = !offer;
    find("[data-needed]").hidden = !need;
    find("[data-needed] span").textContent = automatic ? "Из свободных средств" : "Не хватает в конверте";
    money(find("[data-free-amount]"), funding.needed);
    find("[data-available]").hidden = !offer;
    money(find("[data-available] span"), funding.free);
    useFree.disabled = !canUseFree;
    review.hidden = !offer || canUseFree || !!plan?.items.length;

    const messages = [];
    if (contributions && plan) {
      messages.push("Покрывается " + formatMoney(plan.total) + ".");
      if (nonzero(plan.remaining)) messages.push("Осталось покрыть " + formatMoney(plan.remaining) + ".");
    } else if (automatic) {
      messages.push("Создадим конверт и сразу оплатим покупку.");
    } else if (funding.blocked) {
      messages.push("Распределение приостановлено. Покупку можно записать сейчас.");
    } else if (nonzero(funding.addition)) {
      messages.push("Из свободных возьмём " + formatMoney(funding.addition) + ".");
      if (!gap) messages.push("Останется " + formatMoney(funding.free_after) + ".");
    }
    if (gap) messages.push("В бюджете не хватит " + formatMoney(funding.gap_after) + ".");
    const hint = find("[data-funding-hint]");
    hint.textContent = messages.join(" ");
    hint.hidden = !messages.length;
  }

  if (correction) {
    // Populate before the shared disclosure measures the panel for its slide.
    trigger.addEventListener("click", () => {
      if (trigger.getAttribute("aria-expanded") !== "true") {
        search.value = "";
        filter();
      }
    });
    showPicker = setupDisclosure(trigger, picker);
    trigger.addEventListener("click", () => {
      if (!picker.inert) search.focus();
      else trigger.focus({ preventScroll: true });
    });
  } else {
    trigger.addEventListener("click", () => {
      addChild.hidden = true;
      picker.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      filter();
      search.focus();
    });
  }
  search.addEventListener("input", filter);
  picker.addEventListener("keydown", event => {
    if (event.key === "Escape" && selected) {
      event.preventDefault();
      renderChoice();
      trigger.focus();
    }
    if (event.key === "Enter" && event.target === search && !event.isComposing) {
      event.preventDefault();
      (results.querySelector("button") || create)?.click();
    }
  });
  if (correction) {
    envelopes = JSON.parse(find("#correction-options").textContent);
    selected = envelopes.find(env => env.selected || env.subcategories.some(sub => sub.selected));
    child = selected.subcategories.find(sub => sub.selected);
    renderChoice();
    correction.defaultValue = correction.value;
    trigger.dataset.initialValue = trigger.value;
    return;
  }
  chooseSources.addEventListener("click", () => {
    openCoveragePicker({
      plan, name: selected.name, amount: form.elements.amount.value,
      url: form.dataset.preview, payload: draftPayload, acknowledged: contributions?.acknowledged,
      apply(selection) {
        contributions = selection;
        useFree.checked = false;
        deferCoverage.checked = !selection;
        changed(chooseSources);
      },
    });
  });
  function validateChild() {
    const name = childName.value.trim().replace(/\s+/g, " ");
    const duplicate = selected?.subcategories?.some(item =>
      item.name.toLocaleLowerCase("ru") === name.toLocaleLowerCase("ru"));
    childError.hidden = !duplicate;
    childError.textContent = duplicate ? "Такая категория уже есть." : "";
    childApply.disabled = !name || !childIcon.value || Boolean(duplicate);
    return name;
  }

  function closeChild() {
    childBox.hidden = true;
    trigger.disabled = false;
    childName.value = "";
    childIcon.value = "";
    childIcon.dispatchEvent(new Event("change"));
  }

  function finishChild() {
    closeChild();
    renderChoice();
    trigger.focus({preventScroll: true});
    changed(trigger);
  }

  addChild.addEventListener("click", () => {
    trigger.disabled = true;
    addChild.hidden = true;
    childBox.hidden = false;
    childName.value = child?.name || "";
    childIcon.value = child?.icon_id || "";
    childIcon.dispatchEvent(new Event("change"));
    childApply.textContent = child ? "Готово" : "Добавить";
    changed(trigger);
    validateChild();
    childName.focus();
  });
  childName.addEventListener("input", validateChild);
  childIcon.addEventListener("change", validateChild);
  childBox.addEventListener("keydown", event => {
    if (event.target.closest("dialog") !== form.closest("dialog")) return;
    if (event.key === "Escape") {
      event.preventDefault();
      finishChild();
    } else if (event.key === "Enter" && event.target === childName && !event.isComposing) {
      event.preventDefault();
      childApply.click();
    }
  });
  find("[data-child-cancel]").addEventListener("click", finishChild);
  childApply.addEventListener("click", () => {
    const name = validateChild();
    if (childApply.disabled) return;
    child = {name, icon_id: childIcon.value};
    finishChild();
  });
  create.addEventListener("click", () => {
    window.openExpenseEnvelope(pending || {name: search.value.trim()}, draft => {
      selected = pending = draft;
      child = undefined;
      renderChoice();
      trigger.focus();
      changed?.();
    });
  });
  review.addEventListener("click", () => { reviewing = true; });
  window.addEventListener("focus", () => {
    if (reviewing && form.closest("dialog").open && !form.matches("[aria-busy=true]")) {
      reviewing = false;
      refresh("stale");
    }
  });
  return {
    populate, project, payload, invalidate,
    canSubmit: () => canSave && childBox.hidden,
    restoreLock() {
      disableSave(!canSave);
      useFree.disabled = !canUseFree;
    },
    current: () => selected ? trigger : search,
    reset() {
      closeChild();
      contributions = plan = null;
      pending = selected = child = undefined;
      reviewing = false;
      envelopes = [];
    },
    requested,
  };
}
