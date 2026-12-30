(() => {
  const overview = document.querySelector("[data-envelope-overview]");
  const editor = document.querySelector("#envelope-editor");
  const details = document.querySelector("#envelope-details");
  const changeType = document.querySelector("#envelope-change-type");
  const notice = document.querySelector("#envelope-notice");
  const success = document.querySelector(".toast:not(#envelope-notice)");
  const form = editor.querySelector("form");
  const field = name => form.elements.namedItem(name);
  const title = field("name");
  const type = field("envelope_type");
  const target = field("target_amount");
  const deadline = field("deadline");
  const favorite = field("is_favorite");
  const submit = form.querySelector("[type=submit]");
  const preview = form.querySelector(".envelope-card");
  const placeholder = preview.querySelector(".envelope-icon");
  const neutral = placeholder.style.cssText;
  const question = placeholder.querySelector(".envelope-glyph path").getAttribute("d");
  const cards = [...overview.querySelectorAll("[data-envelope-card]")];
  const typeNames = new Map([...type.options].map(option => [option.value, option.textContent]));
  const hints = {
    required: "Для обязательных трат, например на жильё.",
    everyday: "Для ежедневных трат, например на продукты.",
    discretionary: "Для трат, которые можно отложить.",
    savings: "Для накоплений на цель. Срок необязателен.",
    reserve: "Для непредвиденных трат. Сумма цели необязательна.",
  };
  let timer;
  let current;
  let editing;
  let pending = false;

  function hideNotice() {
    clearTimeout(timer);
    notice.hidden = true;
    success.hidden = true;
  }

  function warn(message) {
    hideNotice();
    // A native modal makes everything outside it inert, including the dismiss button.
    const host = editor.open ? editor : details.open ? details : document.body;
    host.append(notice);
    const split = message.indexOf(". ") + 1;
    notice.querySelector("strong").textContent = split ? message.slice(0, split) : message;
    notice.querySelector("span").textContent = split ? message.slice(split).trim() : "";
    notice.hidden = false;
    timer = setTimeout(hideNotice, 3000);
  }
  notice.querySelector("button").addEventListener("click", hideNotice);
  for (const dialog of [details, editor]) dialog.addEventListener("close", hideNotice);

  async function request(url, body) {
    const response = await fetch(url, {
      method: body ? "POST" : "GET",
      headers: {"X-Requested-With": "XMLHttpRequest"},
      body,
      redirect: "error",
      signal: AbortSignal.timeout(15000),
    });
    if (response.status === 404) {
      throw new Error("Конверт недоступен. Обнови страницу.", {cause: response.status});
    }
    if (!response.ok && ![400, 409].includes(response.status)) throw new Error();
    const result = await response.json();
    if (!response.ok) {
      const error = new Error(Object.values(result.errors).flat().join(" "));
      error.fields = result.errors;
      throw error;
    }
    return result;
  }

  function errorMessage(error) {
    if (error.fields || error.cause === 404) return error.message;
    return "Нет ответа от сервера. Обнови страницу и проверь данные.";
  }

  function amountText(value) {
    const [whole, fraction] = String(value).replace(",", ".").split(".");
    const digits = whole.replace(/\s/g, "").replace(/^0+(?=\d)/, "");
    return digits.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") +
      (Number(fraction) ? "," + fraction.padEnd(2, "0") : "");
  }
  const rub = value => amountText(value) + "\u00a0₽";

  function appearance(container, colors, path) {
    const icon = container.querySelector(".envelope-icon");
    icon.style.cssText = colors || neutral;
    for (const glyph of icon.querySelectorAll(".envelope-glyph path")) {
      glyph.setAttribute("d", path || question);
    }
  }

  function copyIcon(source, destination) {
    appearance(destination, source.querySelector(".envelope-icon").style.cssText,
      source.querySelector(".envelope-glyph path").getAttribute("d"));
  }

  function progress(container, percent) {
    const row = container.querySelector("[data-goal-progress]");
    row.hidden = percent == null;
    if (row.hidden) return;
    row.querySelector("progress").value = percent;
    row.querySelector("b").textContent = percent + "%";
  }

  function atLimit(card) {
    return card?.dataset.favorite !== "true" &&
      cards.filter(item => item.dataset.favorite === "true").length >= Number(overview.dataset.favoriteLimit);
  }

  async function star(card) {
    if (pending) return;
    if (atLimit(card)) return warn(overview.dataset.favoriteWarning);
    hideNotice();
    pending = true;
    const body = new FormData();
    body.set("csrfmiddlewaretoken", field("csrfmiddlewaretoken").value);
    body.set("revision", overview.dataset.revision);
    body.set("is_favorite", String(card.dataset.favorite !== "true"));
    try {
      const url = card.querySelector("[data-open-envelope]").dataset.favoriteUrl;
      const {revision, envelope} = await request(url, body);
      overview.dataset.revision = revision;
      card.dataset.favorite = String(envelope.is_favorite);
      card.querySelector(".envelope-star").setAttribute("aria-pressed", card.dataset.favorite);
      if (details.open) {
        current.envelope = envelope;
        details.querySelector(".envelope-star").setAttribute("aria-pressed", card.dataset.favorite);
      }
      overview.dispatchEvent(new Event("favorite-changed"));
      if (!details.open && !card.getClientRects().length) focusSearch();
    } catch (error) {
      warn(errorMessage(error));
    } finally {
      pending = false;
    }
  }

  function focusSearch() {
    overview.querySelector("[data-search]").focus();
  }

  function showDetails(card, envelope) {
    current = {card, envelope};
    const find = selector => details.querySelector(selector);
    copyIcon(card, details);
    find("[data-name]").textContent = envelope.name;
    find("[data-kind]").textContent = typeNames.get(envelope.envelope_type) + " конверт";
    find(".envelope-star").setAttribute("aria-pressed", String(envelope.is_favorite));
    find("[data-balance-label]").textContent = envelope.target_amount ? "Накоплено" : "Остаток";
    find("[data-balance]").textContent = rub(envelope.balance);
    find("[data-secondary]").hidden = !envelope.target_amount && envelope.spent == null;
    const due = envelope.deadline && new Date(envelope.deadline + "T12:00:00").toLocaleDateString(
      "ru", {day: "numeric", month: "short", year: "numeric"}).replace(/ г\.$/, "");
    const label = find("[data-secondary-label]");
    label.textContent = envelope.target_amount ? (due ? "Цель к " + due : "Цель") : label.dataset.spending;
    find("[data-secondary-value]").textContent = rub(envelope.target_amount ?? envelope.spent ?? 0);
    progress(details, envelope.progress);
    find("[data-description]").hidden = !envelope.description;
    find("[data-description]").textContent = envelope.description;
    details.showModal();
    find(".modal-body").scrollTop = 0;
  }

  details.querySelector("[data-secondary-label]").dataset.spending =
    details.querySelector("[data-secondary-label]").textContent;
  details.querySelector(".envelope-star").addEventListener("click", () => star(current.card));
  details.addEventListener("close", () => {
    if (!current.card.getClientRects().length) focusSearch();
  });
  for (const card of cards) {
    const open = card.querySelector("[data-open-envelope]");
    card.querySelector(".envelope-star").addEventListener("click", () => star(card));
    open.addEventListener("click", async () => {
      if (pending) return;
      hideNotice();
      pending = true;
      try {
        const {revision, envelope} = await request(open.dataset.details);
        if (String(revision) !== overview.dataset.revision) {
          return warn("Бюджет изменился. Обнови страницу.");
        }
        showDetails(card, envelope);
      } catch (error) {
        warn(errorMessage(error));
      } finally {
        pending = false;
      }
    });
  }

  const description = field("description");
  const picker = form.querySelector(".icon-trigger");
  const missing = form.querySelector("[data-missing]");
  const alert = form.querySelector("[role=alert]");
  const cleanName = value => value.trim().replace(/\s+/g, " ");
  const nameKey = value => cleanName(value).toLocaleLowerCase("ru");
  type.setAttribute("aria-describedby", "envelope-type-hint");

  // Keep the keyboard sequence aligned with the single-column phone layout.
  const compact = matchMedia("(max-width: 760px)");
  const optional = form.querySelectorAll(".envelope-links, .envelope-description");
  function orderFields() {
    const active = document.activeElement;
    const section = compact.matches ? ".editor-design" : ".editor-fields";
    const before = compact.matches ? null : form.querySelector(".editor-preview");
    for (const element of optional) {
      form.querySelector(section).insertBefore(element, before);
      if (element.contains(active)) active.focus({preventScroll: true});
    }
  }
  orderFields();
  compact.addEventListener("change", orderFields);

  function setErrors(errors) {
    const detail = {};
    for (const [key, values] of Object.entries(errors)) {
      if (field(key)) detail[key] = values.map(message => ({message}));
    }
    form.dispatchEvent(new CustomEvent("field-errors", {detail}));
    return form.querySelector("[aria-invalid=true]");
  }

  function draftErrors(name, amount) {
    const errors = {};
    const duplicate = name && cards.some(card => card !== editing?.card &&
      nameKey(card.querySelector("h3").textContent) === nameKey(name));
    if ([...name].length > Number(title.dataset.maxlength)) {
      errors.name = ["Сократи название до 100 символов."];
    } else if (duplicate) {
      errors.name = ["Конверт «" + name + "» уже есть. Введи другое название."];
    }
    if ([...description.value].length > Number(description.dataset.maxlength)) {
      errors.description = ["Сократи описание до 1 000 символов."];
    }
    if (amount) {
      const decimal = amount.replace(/\s/g, "").replace(",", ".");
      if (!/^(?:\d+|\d{1,3}(?:[ \u00a0\u202f]\d{3})+)(?:[.,]\d{1,2})?$/.test(amount)
          || Number(decimal) <= 0 || Number(decimal) >= 1e10) {
        errors.target_amount = ["Введи сумму от 0,01 до 9 999 999 999,99 ₽."];
      }
    }
    if (!deadline.disabled && !deadline.validity.valid) errors.deadline = ["Проверь дату."];
    return errors;
  }

  function syncForm() {
    const savings = type.value === "savings";
    const goal = savings || type.value === "reserve";
    form.querySelector("[data-type-hint]").textContent = hints[type.value] || "";
    form.querySelector("[data-target-fields]").hidden = !goal;
    form.querySelector("[data-target-required]").hidden = !savings;
    form.querySelector("[data-deadline]").hidden = !savings;
    form.querySelector("[data-payments]").hidden = goal;
    target.required = savings;
    target.disabled = !goal;
    deadline.disabled = !savings;

    const name = cleanName(title.value);
    const color = form.querySelector(".swatch input:checked");
    const amount = goal ? target.value.trim() : "";
    const errors = draftErrors(name, amount);
    const needs = [];
    if (!name) needs.push("название");
    if (!type.value) needs.push("тип");
    if (savings && !amount) needs.push("сумму цели");
    if (!picker.value) needs.push("иконку");
    if (!color) needs.push("цвет");
    missing.hidden = !needs.length;
    missing.textContent = !name && !type.value && !color && !picker.value
      ? "Введи название и выбери тип, иконку и цвет."
      : "Укажи " + new Intl.ListFormat("ru").format(needs) + ".";
    const invalid = setErrors(errors);
    submit.disabled = Boolean(needs.length || invalid);

    const heading = preview.querySelector("h3");
    heading.textContent = heading.title = name || "Название конверта";
    appearance(preview, color?.closest(".swatch").style.cssText, picker.querySelector("path").getAttribute("d"));
    preview.querySelector(".envelope-star").setAttribute("aria-pressed", String(favorite.checked));
    preview.querySelector("p").hidden = savings || Boolean(amount);
    const row = preview.querySelector(".envelope-target");
    row.hidden = !amount || Boolean(errors.target_amount);
    if (!row.hidden) row.querySelector("span").textContent = "Цель " + rub(amount);
  }

  function openEditor(record, group = "") {
    if (pending) return;
    hideNotice();
    editing = record;
    const previous = record?.envelope;
    form.reset();
    editor.dataset.mode = previous ? "edit" : "create";
    form.querySelector("h2").textContent = previous ? "Редактировать конверт" : "Создать конверт";
    submit.textContent = previous ? "Сохранить изменения" : "Создать";
    form.querySelector("[data-fund]").hidden = Boolean(previous);
    form.querySelector("[data-manage]").hidden = !previous;
    title.value = previous?.name || "";
    type.value = previous?.envelope_type || group;
    target.value = previous?.target_amount ? amountText(previous.target_amount) : "";
    deadline.value = previous?.deadline || "";
    description.value = previous?.description || "";
    favorite.checked = previous?.is_favorite || false;
    field("icon_id").value = previous?.icon_id || "";
    field("icon_id").dispatchEvent(new Event("change"));
    field("color_id").value = previous?.color_id || "";
    // The shared discard dialog compares the current controls against this draft.
    for (const control of form.querySelectorAll("input, textarea, select, .icon-trigger")) {
      control.dataset.initialValue = control.matches("[type=checkbox],[type=radio]") ?
        String(control.checked) : control.value;
    }
    syncForm();
    editor.showModal();
    title.focus({preventScroll: true});
    form.querySelector(".modal-body").scrollTop = form.scrollTop = 0;
    if (!previous) form.querySelector(".palette").scrollTop = 0;
  }

  for (const button of document.querySelectorAll("[data-create-envelope]")) {
    button.addEventListener("click", () => openEditor(null, button.dataset.createEnvelope));
  }
  details.querySelector("[data-edit]").addEventListener("click", () => openEditor(current));
  form.addEventListener("input", event => {
    if (event.target === favorite) {
      if (favorite.checked && atLimit(editing?.card)) {
        favorite.checked = false;
        warn(overview.dataset.favoriteWarning);
      }
    }
    if (event.target.name) syncForm();
  });
  field("icon_id").addEventListener("change", syncForm);
  target.addEventListener("blur", () => {
    if (target.value.trim() && !target.hasAttribute("aria-invalid")) {
      target.value = amountText(target.value.trim());
    }
  });

  function showChange(result) {
    const find = selector => changeType.querySelector(selector);
    copyIcon(preview, changeType);
    find("[data-name]").textContent = cleanName(title.value);
    find("[data-before]").textContent = typeNames.get(result.previous_type);
    find("[data-after]").textContent = typeNames.get(result.proposed_type);
    find("[data-balance]").textContent = rub(result.balance);
    find("[data-target]").hidden = !result.target_amount;
    if (result.target_amount) find("[data-target] strong").textContent = rub(result.target_amount);
    progress(changeType, result.progress);
    find("[data-impact]").textContent = result.target_amount
      ? "Деньги останутся в конверте и пойдут в зачёт цели. История операций сохранится."
      : editing.envelope.target_amount
        ? "Цель перестанет действовать. Остаток и история операций сохранятся."
        : "Деньги останутся в конверте. История операций сохранится.";
    changeType.showModal();
  }

  let confirmation;
  async function save(token) {
    if (pending || submit.disabled) return;
    const urls = editing?.card.querySelector("[data-open-envelope]").dataset;
    const compare = editing && type.value !== editing.envelope.envelope_type && !token;
    const body = new FormData(form);
    body.set("revision", overview.dataset.revision);
    if (token) body.set("confirmation", token);
    hideNotice();
    pending = true;
    form.setAttribute("aria-busy", "true");
    const enabled = form.querySelectorAll("button:enabled, input:enabled, textarea:enabled, select:enabled");
    for (const control of enabled) control.disabled = true;
    let result;
    try {
      result = await request(compare ? urls.previewUrl : urls?.editUrl || form.action, body);
    } catch (error) {
      const invalid = setErrors(error.fields || {});
      if (invalid) {
        invalid.focus();
        invalid.scrollIntoView({block: "nearest"});
      } else {
        alert.textContent = errorMessage(error);
        alert.hidden = false;
        alert.scrollIntoView({block: "nearest"});
      }
    } finally {
      for (const control of enabled) control.disabled = false;
      form.removeAttribute("aria-busy");
      pending = false;
    }
    if (!result) {
      submit.disabled = Boolean(form.querySelector("[aria-invalid=true]"));
      form.querySelector("[aria-invalid=true]")?.focus({preventScroll: true});
    } else if (compare) {
      confirmation = result.token;
      showChange(result);
    } else {
      submit.disabled = true;
      window.location.reload();
    }
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    save();
  });
  changeType.querySelector("[data-confirm-type]").addEventListener("click", () => {
    changeType.close();
    save(confirmation);
  });
})();
