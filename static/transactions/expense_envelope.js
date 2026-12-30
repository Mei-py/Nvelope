// Purpose selection stays local to the purchase draft until the server posts it.
function setupExpenseEnvelope(form, { money, setIcon, changed, refresh }) {
  const find = selector => form.querySelector(selector);
  const trigger = find("[data-choice]");
  const picker = find("#expense-picker, #correction-picker");
  const correction = find("[data-purpose-value]");
  const search = picker.querySelector("input");
  const results = picker.querySelector(".expense-results");
  const create = find("[data-create-envelope]");
  const summary = find("[data-funding]");
  const useFree = form.elements.use_free;
  const after = find("[data-envelope-after]");
  const review = find("[data-review-funds]");
  const preview = find(".expense-preview");
  const url = new URL(location.href);
  let requested = url.searchParams.get("expense_envelope");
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
      if (useFree) useFree.checked = false;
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
    content(trigger, child ? {...selected, icon_id: child.icon_id} : selected, selected.name,
      child?.name || (selected === pending ? "Новый конверт" : "Без категории"));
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
    useFree.checked = false;
    renderChoice();
    if (reset) trigger.dataset.initialValue = trigger.value;
    invalidate();
  }

  function payload(body) {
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
    const {amount, account_id, effective_date} = form.elements;
    if (!field || [amount, account_id, effective_date].includes(field)) {
      useFree.checked = false;
      summary.hidden = after.hidden = true;
    }
    disableSave(true);
    const option = form.elements.account_id.selectedOptions[0];
    find(".expense-preview h3").textContent = option ? option.text + " после покупки" : "После покупки";
  }

  function summaryLine(element, label, amount) {
    element.querySelector("span").textContent = label;
    money(element.querySelector("b"), amount);
  }

  function project(funding) {
    if (!funding || !selected || !childBox.hidden) return;
    disableSave(!funding.can_save);
    const first = selected === pending;
    const need = !/^0(?:\.0+)?$/.test(funding.needed);
    const short = !/^0(?:\.0+)?$/.test(funding.missing);
    after.hidden = funding.outside || short || funding.blocked;
    if (!after.hidden) summaryLine(after, "В конверте «" + selected.name + "» останется", funding.after);
    summary.hidden = !need && !funding.outside && !funding.blocked;
    if (summary.hidden) return;
    const hint = find("[data-funding-hint]");
    const available = find("[data-available]");
    const needed = find("[data-needed]");
    const offer = !first && !short && !funding.blocked && !funding.outside;
    find("[data-use-free]").hidden = !offer;
    if (!offer) useFree.checked = false;
    review.hidden = funding.outside || !(short || funding.blocked);
    summary.classList.toggle("funding-warning", !funding.can_save);
    available.hidden = first || funding.outside;
    needed.hidden = funding.outside;
    if (funding.outside) {
      hint.textContent = "Счёт вне бюджета. Выбор конверта нужен для отчётов. Остаток конверта не изменится.";
      return;
    }
    summaryLine(available, "В конверте «" + selected.name + "»", funding.balance);
    summaryLine(needed, first ? "Из свободных средств" : "Не хватает", funding.needed);
    const sum = document.createElement("span");
    if (funding.blocked) {
      hint.textContent = "Распределение недоступно. Сначала восстанови отрицательный баланс счёта.";
    } else if (short) {
      money(sum, funding.free);
      const missing = document.createElement("span");
      money(missing, funding.missing);
      hint.textContent = "Свободно " + sum.textContent + ". До сохранения нужно найти ещё " + missing.textContent + ".";
    } else if (first) {
      hint.textContent = "Создадим «" + selected.name + "» и сразу оплатим покупку.";
    } else {
      money(find("[data-free-amount]"), funding.needed);
      const accepted = useFree.checked && funding.free_after != null;
      money(sum, accepted ? funding.free_after : funding.free);
      hint.textContent = (accepted ? "Останется свободно " : "Свободно ") + sum.textContent + ".";
    }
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
      if (useFree) useFree.checked = false;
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
    restoreLock: () => disableSave(!canSave),
    current: () => selected ? trigger : search,
    reset() {
      closeChild();
      pending = selected = child = undefined;
      reviewing = false;
      envelopes = [];
    },
    requested,
  };
}
