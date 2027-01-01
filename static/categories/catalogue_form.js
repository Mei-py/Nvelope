// Shared draft, preview and save flow for the two catalogue editors.
let catalogueOpening = false;

function setupCatalogueForm(dialog, options) {
  const form = dialog.querySelector("form");
  const name = form.elements.namedItem("name");
  const revision = form.elements.namedItem("revision");
  const icon = form.elements.namedItem("icon_id");
  const iconTrigger = form.querySelector(".icon-trigger");
  const colors = [...form.querySelectorAll("input[name=color_id]")];
  const colorById = new Map(colors.map(input => [input.value, input.closest(".swatch")]));
  const preview = form.querySelector(options.previewSelector);
  const previewIcon = preview.querySelector("[data-preview-icon]");
  const previewSvg = previewIcon.querySelector("svg");
  const phone = matchMedia("(max-width: 760px)");
  const submit = form.querySelector("button[type=submit]");
  const triggers = [...document.querySelectorAll(options.triggerSelector)];
  const feedback = form.querySelector(options.feedbackSelector);
  const alert = feedback.querySelector("[role=alert]");
  const refresh = feedback.querySelector(options.refreshSelector);
  const pageError = document.querySelector(options.openErrorSelector);
  const actionButtons = [...form.querySelectorAll("[data-catalogue-action]")];
  const watchedFields = new Set(["name", "icon_id", "color_id", ...(options.extraFields ?? [])]);
  let editing = null;
  let errors = {};
  let reviewMessage = "";
  let refreshRequired = false;
  let initializing = false;
  let opener = null;
  let inline = null;
  const existing = document.createElement("button");
  existing.type = "button";
  existing.className = "btn btn-secondary";
  existing.hidden = true;
  name.closest(".field").append(existing);
  existing.addEventListener("click", () => {
    dialog.close();
    inline.done(existing.value);
  });

  dialog.addEventListener("create-inline", ({ detail }) => {
    inline = detail;
    opener = document.activeElement;
    prepareDraft(detail.data, form.action);
    name.value = detail.search || "";
    refreshValidation();
    dialog.showModal();
    name.focus();
  });

  // Keep pasted names intact so their length can be validated without truncation.
  name.removeAttribute("maxlength");

  function displayName() {
    // Match the server's canonical spacing without modifying the entered value.
    return name.value.replace(/[\t\x1f \u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]+/g, " ")
      .replace(/^ +| +$/g, "");
  }

  function setColor(element, colorId) {
    const swatch = colorById.get(colorId);
    if (!swatch) {
      element.style.removeProperty("--light-icon");
      element.style.removeProperty("--dark-icon");
      return false;
    }
    for (const theme of ["light", "dark"]) {
      const shade = part => swatch.style.getPropertyValue(`--${theme}-${part}`).trim();
      element.style.setProperty(`--${theme}-icon`,
        `linear-gradient(150deg,${shade("flap")},${shade("front")} 58%,${shade("shadow")})`);
    }
    return true;
  }

  function renderPreview(fallback, colorId) {
    preview.querySelector("[data-preview-name]").textContent = displayName() || fallback;
    const path = iconTrigger.querySelector("path").getAttribute("d");
    previewSvg.querySelector("path").setAttribute("d", path || "");
    // The pinned phone preview shows each choice as soon as it is made.
    const hasColor = setColor(previewIcon, colorId);
    const showIcon = Boolean(path) && (hasColor || phone.matches);
    previewIcon.dataset.styled = String(hasColor && (showIcon || phone.matches));
    previewSvg.toggleAttribute("hidden", !showIcon);
    preview.querySelector("[data-preview-placeholder]").hidden = showIcon;
  }

  function localErrors() {
    if (/[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/.test(name.value)) {
      return { name: [{ message: "Введите название в одну строку.", code: "invalid" }] };
    }
    if ([...displayName()].length > 100) return { name: [{ message: "Не более 100 символов.", code: "max_length" }] };
    return {};
  }

  function knownField(fieldName) {
    if (fieldName === "name" || fieldName === "icon_id") return true;
    return options.knownField(fieldName, controls);
  }

  function refreshValidation() {
    const styleComplete = options.updatePreview(controls);
    const match = inline?.items.find(item =>
      item.name.toLocaleLowerCase("ru") === displayName().toLocaleLowerCase("ru"));
    existing.hidden = !match;
    if (match) {
      existing.textContent = "Выбрать «" + match.name + "»";
      existing.value = match.id;
    }
    const allErrors = { ...errors, ...localErrors() };
    const fields = Object.fromEntries(Object.entries(allErrors).filter(([field]) => knownField(field)));
    const others = Object.entries(allErrors).filter(([field]) => !knownField(field)).flatMap(([, entries]) => entries);
    form.dispatchEvent(new CustomEvent("field-errors", { detail: fields }));
    const message = reviewMessage || others.map(entry => entry.message).join(" ");
    feedback.hidden = !message;
    alert.hidden = !message;
    alert.textContent = message;
    refresh.hidden = !refreshRequired;
    submit.disabled = form.matches("[aria-busy=true]") || refreshRequired ||
      !revision.value || !displayName() || !icon.value || !styleComplete || Boolean(Object.keys(allErrors).length);
    for (const button of actionButtons) {
      button.disabled = form.matches("[aria-busy=true]") || refreshRequired || button.dataset.actionReady !== "true";
    }
  }

  function clearErrors() {
    errors = {};
    reviewMessage = "";
  }

  const controls = {
    get editing() { return editing; },
    get refreshRequired() { return refreshRequired; },
    selectedColor: () => colors.find(input => input.checked)?.value,
    setColor,
    renderPreview,
    refreshValidation,
    clearErrors,
  };

  function prepareDraft(data, url) {
    initializing = true;
    editing = data[options.recordKey];
    errors = {};
    reviewMessage = "";
    refreshRequired = false;
    form.action = url;
    revision.defaultValue = revision.value = data.revision;
    name.defaultValue = name.value = editing?.name ?? "";
    icon.defaultValue = icon.value = editing?.icon_id ?? "";
    iconTrigger.dataset.initialValue = icon.value;
    icon.value = icon.defaultValue;
    icon.dispatchEvent(new Event("change", { bubbles: true }));
    for (const color of colors) color.defaultChecked = color.checked = color.value === editing?.color_id;
    submit.textContent = editing ? "Сохранить" : "Создать";
    options.prepareDraft(data, controls);
    for (const button of actionButtons) {
      const action = button.dataset.catalogueAction;
      const actionUrl = data.actions?.[`${action}_url`] || "";
      button.dataset.actionUrl = actionUrl;
      button.dataset.actionReady = String(Boolean(editing && actionUrl && (action !== "delete" || data.actions?.can_delete)));
    }
    const deleteHint = form.querySelector("[data-delete-hint]");
    if (deleteHint) deleteHint.hidden = !editing || data.actions?.can_delete !== false;
    refreshValidation();
    form.querySelector(".modal-body").scrollTop = 0;
    form.querySelector(".palette").scrollTop = 0;
    initializing = false;
  }

  async function open(trigger) {
    if (catalogueOpening || document.querySelector(".modal[open]")) return;
    catalogueOpening = true;
    trigger.disabled = true;
    pageError.hidden = true;
    const url = trigger.getAttribute(options.urlAttribute);
    try {
      const response = await fetch(url, {
        headers: { "Accept": "application/json", "X-Requested-With": "XMLHttpRequest" },
        redirect: "error", cache: "no-store", signal: AbortSignal.timeout(10000),
      });
      if (!response.ok) throw new Error("Catalogue draft unavailable");
      const data = await response.json();
      if (document.querySelector(".modal[open]")) return;
      prepareDraft(data, url);
      trigger.disabled = false;
      opener = trigger;
      dialog.showModal();
      if (!editing) form.querySelector(".palette").scrollTop = 0;
      name.focus();
    } catch {
      pageError.textContent = "Не удалось открыть форму. Обновите страницу или попробуйте ещё раз.";
      pageError.hidden = false;
      trigger.disabled = false;
      trigger.focus();
    } finally {
      initializing = false;
      catalogueOpening = false;
      trigger.disabled = false;
    }
  }

  for (const trigger of triggers) {
    trigger.disabled = false;
    trigger.addEventListener("click", () => open(trigger));
  }

  function fieldChanged(event) {
    if (initializing || !watchedFields.has(event.target.name)) return;
    delete errors[event.target.name];
    for (const field of Object.keys(errors)) if (!knownField(field)) delete errors[field];
    refreshValidation();
  }
  name.addEventListener("input", fieldChanged);
  form.addEventListener("change", fieldChanged);
  phone.addEventListener("change", () => {
    if (dialog.open) options.updatePreview(controls);
  });

  dialog.addEventListener("close", () => {
    if (!opener) return;
    inline = null;
    const previous = opener;
    opener = null;
    previous.focus();
    reviewMessage = "";
    refreshRequired = false;
    errors = {};
    feedback.hidden = true;
  });

  function requireRefresh(message, label = "Обновить данные") {
    refreshRequired = true;
    reviewMessage = message;
    refresh.textContent = label;
    refreshValidation();
    feedback.scrollIntoView({ block: "nearest" });
    if (inline) return;
    showCatalogueRecovery(label === "Проверить список" ? "uncertain" : "stale", message, () => location.reload(), refresh);
  }

  refresh.addEventListener("click", () => {
    confirmDiscard(() => {
      if (!inline) return location.reload();
      dialog.close();
      inline.done();
    });
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    save();
  });

  async function save(confirmation) {
    if (submit.disabled || refreshRequired || form.matches("[aria-busy=true]")) return;
    const body = new FormData(form);
    if (confirmation) body.set("confirmation", confirmation);
    const enabled = [...form.querySelectorAll(":is(button, input:not([type=hidden]), select):enabled")];
    form.setAttribute("aria-busy", "true");
    for (const control of enabled) control.disabled = true;
    submit.textContent = "Сохранение…";
    errors = {};
    reviewMessage = "";
    refreshValidation();
    let saved = false;
    try {
      const response = await fetch(form.action, {
        method: "POST", body, headers: { ...(inline ? {"X-Inline-Create": "1"} : {}), "Accept": "application/json", "X-Requested-With": "XMLHttpRequest" },
        redirect: "error", signal: AbortSignal.timeout(15000),
      });
      if (response.status === 422) {
        errors = (await response.json()).errors;
      } else if (response.status === 409) {
        requireRefresh("Данные бюджета изменились. Правки остались в форме. Обновите данные перед сохранением.");
      } else if (response.status === 404) {
        requireRefresh(options.unavailableMessage);
      } else if (response.status === (editing ? 200 : 201)) {
        const result = await response.json();
        if (result.reassignment && options.confirmReassignment) {
          options.confirmReassignment(result.reassignment, save);
          return;
        }
        if (typeof result.message !== "string") throw new Error("Invalid save response");
        if (inline) {
          inline.onCreated?.();
          dialog.close();
          inline.done(result[options.recordKey + "_id"]);
          return;
        }
        saved = true;
        location.reload();
      } else {
        throw new Error("Unexpected save response");
      }
    } catch {
      requireRefresh("Не удалось подтвердить сохранение. Правки остались в форме. Проверьте актуальный список после восстановления связи.", "Проверить список");
    } finally {
      if (!saved) {
        form.removeAttribute("aria-busy");
        for (const control of enabled) control.disabled = false;
        submit.textContent = editing ? "Сохранить" : "Создать";
        refreshValidation();
        form.querySelector("[aria-invalid=true]:enabled")?.focus();
        if (!feedback.hidden) feedback.scrollIntoView({ block: "nearest" });
      }
    }
  }

  return controls;
}
