(() => {
  const dialog = document.getElementById("create-account");
  if (!dialog?.showModal) return;
  const form = dialog.querySelector("form");
  const fields = form.elements;
  const settingsToggle = form.querySelector(".account-settings-toggle");
  const settings = form.querySelector("#account-settings");
  const appearance = form.querySelector("#account-appearance");
  fields.account_type.querySelector('option[value=""]').hidden = true;

  function showSettings(open) {
    // Keep both drafts in the form. Only the visible panel accepts focus and clicks.
    settings.inert = !open;
    appearance.inert = open;
    settingsToggle.querySelector("span").textContent = open ? "К цветам и иконке" : "Доп. настройки";
    settingsToggle.setAttribute("aria-expanded", String(open));
  }
  settingsToggle.addEventListener("click", () => showSettings(settings.inert));
  form.querySelector(".account-design").addEventListener("invalid", event => {
    showSettings(settings.contains(event.target));
  }, true);

  const preview = form.querySelector(".account-preview");
  const picture = preview.querySelector(".pic");
  const title = dialog.querySelector("#create-account-title");
  const creationTitle = title.textContent;
  const first = fields.is_default.disabled;
  let editing = null;
  const inline = form.hasAttribute("data-inline");
  let purchase;
  if (inline) {
    const hint = form.querySelector("#opening-hint");
    fields.opening_amount.setAttribute("aria-describedby", hint.id);
    function explainOpening() {
      hint.textContent = !purchase.standalone && fields.opening_date.value === purchase.date
        ? "Сколько денег было на счёте до этой операции?" : "Сколько денег было на счёте на дату открытия счёта?";
    }
    fields.opening_date.addEventListener("input", explainOpening);
    dialog.addEventListener("create-inline", ({ detail }) => {
      purchase = detail;
      form.dataset.revision = detail.revision;
      fields.opening_date.max = fields.opening_date.defaultValue = fields.opening_date.value = detail.date;
      explainOpening();
      dialog.showModal();
      fields.namedItem("name").focus();
      renewToken();
    });
  }
  let loading;
  const hints = {
    debit: "Для повседневных покупок и платежей картой.",
    savings: "Для денег, которые ты откладываешь.",
    cash: "Для наличных денег в кошельке или дома.",
    other: "Для счёта, который не подходит под остальные типы.",
  };

  function updateType() {
    const type = fields.account_type.value;
    form.querySelector("[data-type-hint]").textContent = hints[type] || "";
    form.querySelector("[data-bank]").hidden = type === "cash";
    fields.bank_name.disabled = type === "cash";
    if (!editing) fields.include_in_budget.checked = type !== "savings";
    form.querySelector("[data-savings-hint]").hidden = !!editing || type !== "savings";
  }

  // Format the draft as text. Django validates the actual amount with Decimal.
  function previewAmount(value) {
    if (!/^(?:[0-9]+|[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+)(?:[.,][0-9]{1,2})?$/.test(value)) {
      return "—";
    }
    const [whole, fraction = ""] = value.replace(/\s/g, "").split(/[.,]/);
    const digits = whole.replace(/^0+(?=\d)/, "");
    if (digits.length > 10) return "—";
    const rubles = digits.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");
    const cents = fraction.padEnd(2, "0");
    return rubles + (cents === "00" ? "" : "," + cents) + "\u00a0₽";
  }

  function updatePreview() {
    form.classList.toggle("wide-opening-amount", fields.opening_amount.value.length > 12);
    const bank = fields.bank_name.disabled ? "" : fields.bank_name.value.trim();
    const type = fields.account_type.value ? fields.account_type.selectedOptions[0].textContent : "Тип не выбран";
    preview.querySelector("[data-name]").textContent = fields.name.value.trim() || "Название счёта";
    preview.querySelector("[data-description]").textContent = bank ? bank + " · " + type : type;
    preview.querySelector("[data-amount]").textContent = editing?.balance ?? previewAmount(fields.opening_amount.value);
    preview.querySelector("[data-default]").hidden = !fields.is_default.checked;
    preview.querySelector("[data-excluded]").hidden = fields.include_in_budget.checked;
  }

  function updateAppearance() {
    const path = form.querySelector(".icon-trigger path").getAttribute("d");
    picture.querySelector("path").setAttribute("d", path || "");
    const swatch = form.querySelector(".swatch input:checked")?.closest(".swatch");
    for (const theme of ["light", "dark"]) {
      const property = "--" + theme + "-icon";
      if (!swatch) {
        picture.style.removeProperty(property);
        continue;
      }
      const color = part => swatch.style.getPropertyValue("--" + theme + "-" + part);
      picture.style.setProperty(property,
        `linear-gradient(150deg,${color("flap")},${color("front")} 58%,${color("shadow")})`);
    }
  }

  const touched = new Set();
  const removeAccount = form.querySelector("[data-remove-account]");
  const submit = form.querySelector("[type=submit]");
  const alert = form.querySelector("[role=alert]");
  const recovery = form.querySelector("[data-recovery]");
  const retryValidation = form.querySelector("[data-retry-validation]");
  let token = fields.creation_token;
  const confirmDefault = document.getElementById("replace-default");
  let confirmation = "";
  let valid = false;
  let timer;
  let pending;
  let refreshing;
  let stale = false;
  let retryBody = null;
  let frozenControls = [];

  function showRecovery(retry = false) {
    recovery.hidden = false;
    retryValidation.hidden = !retry;
  }

  function hideRecovery() {
    recovery.hidden = true;
    retryValidation.hidden = true;
  }

  function freezeDraft(body) {
    if (retryBody) return;
    retryBody = body;
    frozenControls = [...form.querySelectorAll(fieldSelector + ", [data-correction], [data-reconcile-edit], [data-remove-account]")].filter(
      control => !control.disabled
    );
    frozenControls.forEach(control => { control.disabled = true; });
  }

  function releaseDraft() {
    retryBody = null;
    frozenControls.forEach(control => { control.disabled = false; });
    frozenControls = [];
  }

  function conflict(message) {
    stale = true;
    invalidate();
    releaseDraft();
    showRecovery();
    report(message);
  }

  function updateReplacement() {
    const required = editing?.fields.is_default && !fields.is_default.checked;
    form.querySelector("[data-replacement]").hidden = !required;
    fields.replacement_id.disabled = !required;
    fields.replacement_id.required = !!required;
    if (!required) fields.replacement_id.value = "";
  }

  function setMode(record) {
    editing = record;
    form.toggleAttribute("data-editing", !!record);
    title.textContent = record ? "Редактировать счёт" : creationTitle;
    submit.textContent = record ? "Сохранить" : "Создать";
    token = record ? fields.edit_token : fields.creation_token;
    fields.edit_token.disabled = !record;
    fields.creation_token.disabled = !!record;
    fields.opening_amount.disabled = !!record;
    fields.opening_date.disabled = !!record;
    fields.is_default.disabled = record ? fields.replacement_id.options.length <= 2 : first;
    form.querySelector("[data-current-balance]").textContent = record?.balance || "";
    if (removeAccount) {
      const deleting = record?.lifecycle_action === "delete";
      removeAccount.disabled = !record;
      removeAccount.classList.toggle("btn-danger", deleting);
      removeAccount.classList.toggle("btn-secondary", !deleting);
      removeAccount.querySelector("use").setAttribute("href", deleting ? "#settings-delete" : "#settings-archive");
      removeAccount.querySelector("span").textContent = deleting ? "Удалить счёт" : "В архив";
    }
    const correction = form.querySelector("[data-correction]");
    correction.hidden = !record?.can_correct;
    correction.disabled = !record?.can_correct;
    updateReplacement();
  }

  function showEdit(record, button) {
    stale = false;
    hideRecovery();
    invalidate();
    setMode(record);
    fields.edit_token.value = record.edit_token;
    for (const [key, value] of Object.entries(record.fields)) {
      const field = fields.namedItem(key);
      if (field.type === "checkbox") field.checked = value;
      else field.value = value;
    }
    // Sync the picker without treating the loaded selection as a user change.
    fields.icon_id.dispatchEvent(new Event("change"));
    for (const option of fields.replacement_id.options) {
      option.hidden = !option.value || option.value === button.dataset.accountId;
    }
    for (const field of form.querySelectorAll("input:not([type=hidden]), textarea, select[name], .icon-trigger")) {
      field.dataset.initialValue = field.matches("[type=checkbox],[type=radio]") ? field.checked : field.value;
    }
    updateReplacement();
    updateType();
    updatePreview();
    updateAppearance();
    dialog.showModal();
    fields.name.focus();
  }

  async function loadEdit(button) {
    loading?.abort();
    const request = new AbortController();
    loading = request;
    const error = document.getElementById("edit-error");
    error.hidden = true;
    try {
      const response = await fetch(button.dataset.editUrl, {
        redirect: "error", signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
      });
      if (!response.ok) throw new Error("Account unavailable");
      const record = await response.json();
      if (request.signal.aborted || dialog.open) return;
      if (record.revision !== form.dataset.revision) {
        error.textContent = "Счета изменились. Обнови страницу.";
        error.hidden = false;
        return;
      }
      showEdit({ ...record, accountId: button.dataset.accountId, url: button.dataset.editUrl, validate: button.dataset.validateUrl,
        removalUrl: button.dataset.removalUrl, openingUrl: button.dataset.openingUrl }, button);
    } catch {
      if (request.signal.aborted) return;
      error.textContent = "Не удалось открыть счёт. Обнови страницу и попробуй снова.";
      error.hidden = false;
    }
  }

  function editConfirmation(result) {
    const modal = document.getElementById("confirm-edit");
    const changes = [];
    if (fields.include_in_total.checked !== editing.fields.include_in_total) {
      changes.push(fields.include_in_total.checked ? "учитывать в общей сумме" : "исключить из общей суммы");
    }
    if (fields.include_in_budget.checked !== editing.fields.include_in_budget) {
      changes.push(fields.include_in_budget.checked ? "включить в бюджет" : "исключить из бюджета");
    }
    if (fields.is_default.checked !== editing.fields.is_default) changes.push("сменить основной счёт");
    modal.querySelector("[data-confirm-account]").textContent =
      `«${fields.name.value.trim()}» — ${changes.join(", ")}.`;
    for (const side of ["before", "after"]) {
      for (const key of ["total", "budget"]) {
        modal.querySelector(`[data-${side}-${key}]`).textContent = result[side][key];
      }
      modal.querySelector(`[data-${side}-default]`).textContent = result["default_" + side];
    }
    modal.querySelector("[data-default-change]").hidden = fields.is_default.checked === editing.fields.is_default;
    return modal;
  }

  function report(message) {
    alert.textContent = message;
    alert.hidden = false;
    alert.scrollIntoView({ block: "nearest" });
  }

  async function renewToken() {
    refreshing?.abort();
    const request = new AbortController();
    refreshing = request;
    fields.creation_token.value = "";
    try {
      const response = await fetch(form.dataset.tokenUrl, {
        redirect: "error",
        signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
      });
      if (!response.ok) throw new Error("Token unavailable");
      const result = await response.json();
      if (request.signal.aborted) return;
      if (result.revision !== form.dataset.revision) {
        if (!editing) conflict("Бюджет изменился. Обнови данные перед созданием счёта.");
        return;
      }
      fields.creation_token.value = result.creation_token;
      if (!editing && !stale) submit.disabled = !valid;
      if (!editing && !stale && dialog.open) {
        hideRecovery();
        validate();
      }
    } catch {
      if (!request.signal.aborted && !editing) {
        report("Не удалось получить ключ новой формы. Попробуй ещё раз.");
        showRecovery(true);
      }
    }
  }

  function display(errors) {
    const fieldErrors = {};
    const general = [];
    for (const [name, messages] of Object.entries(errors)) {
      if (name === "__all__" || !fields.namedItem(name)) {
        general.push(...messages.map(item => item.message));
      } else {
        fieldErrors[name] = messages;
      }
    }
    form.dispatchEvent(new CustomEvent("field-errors", { detail: fieldErrors }));
    const invalid = form.querySelector(".account-design [aria-invalid=true]");
    if (invalid) showSettings(settings.contains(invalid));
    if (general.length) report(general.join(" "));
  }

  async function validate() {
    clearTimeout(timer);
    // A valid, unchanged draft may already have committed after a lost response.
    if (valid || stale || retryBody || form.matches("[aria-busy=true]") || !dialog.open) return;
    if (!token.value) return;
    pending?.abort();
    const request = new AbortController();
    pending = request;
    try {
      const response = await fetch(editing?.validate ?? form.dataset.validate, {
        method: "POST",
        body: new FormData(form),
        redirect: "error",
        signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
      });
      const { errors, error } = await response.json();
      if (request.signal.aborted || !dialog.open) return;
      if (!response.ok) {
        if (response.status === 409) return conflict(error || "Бюджет изменился. Обнови данные.");
        throw new Error("Validation failed");
      }
      hideRecovery();
      valid = Object.keys(errors).length === 0;
      submit.disabled = !valid || !token.value;
      const visible = {};
      for (const name of touched) {
        if (errors[name] && !fields[name]?.disabled) visible[name] = errors[name];
      }
      if (settings.inert) {
        for (const field of settings.querySelectorAll("[name]:enabled")) {
          if (errors[field.name]) visible[field.name] = errors[field.name];
        }
      }
      if (errors.__all__) visible.__all__ = errors.__all__;
      display(visible);
    } catch {
      if (request.signal.aborted || !dialog.open) return;
      report("Не удалось проверить поля. Проверь соединение и повтори ввод.");
      showRecovery(true);
    }
  }

  retryValidation.addEventListener("click", () => {
    if (!token.value && !editing) renewToken();
    else validate();
  });

  fields.account_type.addEventListener("change", () => {
    updateType();
    updatePreview();
    validate();
  });
  fields.is_default.addEventListener("change", updateReplacement);
  fields.replacement_id.addEventListener("change", validate);
  form.addEventListener("change", ({ target }) => {
    if (target.name === "icon_id" || target.name === "color_id") {
      updateAppearance();
      invalidate();
      validate();
    }
  });
  function invalidate() {
    valid = false;
    confirmation = "";
    submit.disabled = true;
    pending?.abort();
    clearTimeout(timer);
  }
  form.addEventListener("input", ({ target }) => {
    if (!target.name) return;
    if (target.name !== "comment") updatePreview();
    invalidate();
    timer = setTimeout(validate, 350);
  });
  form.addEventListener("focusout", ({ target, relatedTarget }) => {
    if (!dialog.open || !target.name || target.matches("select, [type=checkbox], [type=radio]")) return;
    // A blur error above the settings button can move it between pointerdown and click.
    if (relatedTarget === settingsToggle && target.name === "name" && !target.value.trim()) return;
    touched.add(target.name);
    validate();
  });
  form.addEventListener("reset", () => {
    showSettings(false);
    releaseDraft();
    stale = false;
    hideRecovery();
    invalidate();
    if (editing) {
      for (const field of form.querySelectorAll("[data-initial-value]")) delete field.dataset.initialValue;
      form.querySelector(".icon-trigger").dataset.initialValue = "";
      fields.edit_token.value = "";
      fields.icon_id.value = "";
      fields.icon_id.dispatchEvent(new Event("change"));
      setMode(null);
    } else if (!inline) {
      renewToken();
    }
    touched.clear();
    // The browser restores default values after dispatching the reset event.
    queueMicrotask(() => {
      updateType();
      updatePreview();
      updateAppearance();
      form.querySelector(".palette").scrollTop = 0;
    });
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (submit.disabled || !token.value || stale || form.matches("[aria-busy=true]")) return;
    clearTimeout(timer);
    pending?.abort();
    display({});
    hideRecovery();
    const body = retryBody ?? new FormData(form);
    if (!retryBody && confirmation) body.set("confirmation", confirmation);
    form.setAttribute("aria-busy", "true");
    const enabled = form.querySelectorAll("button:enabled, input:enabled, textarea:enabled, select:enabled");
    for (const control of enabled) control.disabled = true;
    submit.textContent = "Сохранение…";
    let result;
    let status;
    try {
      const response = await fetch(editing?.url ?? form.action, {
        method: "POST", body, headers: inline ? {"X-Inline-Create": "1"} : {}, redirect: "error", signal: AbortSignal.timeout(15000),
      });
      status = response.status;
      result = await response.json();
      if (status === 200 && result.message && inline) {
        form.removeAttribute("aria-busy");
        for (const control of enabled) control.disabled = false;
        submit.textContent = "Создать";
        dialog.close();
        purchase.done(String(result.account_id));
        return;
      }
      if (status === 200 && result.message) {
        window.location.reload();
        return;
      }
    } catch {
      // The write may already have committed. Keep the token and skip live validation.
    }
    form.removeAttribute("aria-busy");
    for (const control of enabled) control.disabled = false;
    submit.textContent = editing ? "Сохранить" : "Создать";
    if (status === 422 && result?.errors) {
      releaseDraft();
      invalidate();
      display(result.errors);
      form.querySelector("[aria-invalid=true]")?.focus();
    } else if (status === 409 && result?.confirmation) {
      releaseDraft();
      const prompt = editing ? editConfirmation(result) : confirmDefault;
      if (prompt.open) return;
      prompt.returnValue = "";
      prompt.addEventListener("close", () => {
        if (prompt.returnValue !== "confirm") return;
        confirmation = result.confirmation;
        form.requestSubmit();
      }, { once: true });
      prompt.showModal();
    } else if (status === 409 && result?.error) {
      conflict(result.error);
    } else {
      freezeDraft(body);
      submit.textContent = "Повторить";
      report(editing ? "Ответ не получен. Проверь изменения перед повторной отправкой."
        : "Не удалось получить ответ. Повтори отправку — второй счёт не появится.");
      showRecovery();
    }
  });
  updateType();
  updatePreview();
  updateAppearance();
  for (const trigger of document.querySelectorAll('[data-open-dialog="create-account"]')) {
    trigger.addEventListener("click", () => loading?.abort());
    trigger.disabled = false;
  }
  for (const trigger of document.querySelectorAll("[data-edit-url]")) {
    trigger.disabled = false;
    trigger.addEventListener("click", () => loadEdit(trigger));
  }
  removeAccount?.addEventListener("click", () => {
    if (!editing || stale || form.matches("[aria-busy=true]")) return;
    if ([...form.querySelectorAll(fieldSelector)].some(isEdited)) {
      report("Сначала сохрани изменения счёта или отмени редактирование.");
      return;
    }
    document.dispatchEvent(new CustomEvent("remove-account", { detail: {
      url: editing.removalUrl, revision: editing.revision, action: editing.lifecycle_action,
    }}));
  });
  form.querySelector("[data-reconcile-edit]").addEventListener("click", () => {
    if (!editing || form.matches("[aria-busy=true]")) return;
    if ([...form.querySelectorAll(fieldSelector)].some(isEdited)) {
      report("Сначала сохрани изменения счёта или отмени редактирование.");
      return;
    }
    const accountId = editing.accountId;
    dialog.close();
    document.dispatchEvent(new CustomEvent("reconcile-account", {detail: {accountId}}));
  });
  form.querySelector("[data-correction]").addEventListener("click", () => {
    if (!editing?.can_correct) return;
    if ([...form.querySelectorAll(fieldSelector)].some(isEdited)) {
      report("Сначала сохрани изменения счёта или отмени редактирование.");
      return;
    }
    document.dispatchEvent(new CustomEvent("open-opening-correction", { detail: editing }));
  });
  document.addEventListener("account-opening-conflict", ({ detail }) => {
    if (dialog.open && editing) conflict(detail);
  });

  // Both account forms share the same explicit discard warning before reload.
  const refreshDialog = document.getElementById("refresh-account-draft");
  for (const button of document.querySelectorAll("[data-refresh-draft]")) {
    button.addEventListener("click", () => {
      if (refreshDialog.open) return;
      refreshDialog.returnValue = "";
      refreshDialog.addEventListener("close", () => {
        if (refreshDialog.returnValue !== "confirm") return;
        if (!inline) return window.location.reload();
        dialog.close();
        purchase.done();
      }, { once: true });
      refreshDialog.showModal();
    });
  }
})();
