(() => {
  const dialog = document.getElementById("opening-correction");
  if (!dialog?.showModal) return;
  const form = dialog.querySelector("form");
  const confirm = document.getElementById("confirm-opening");
  const submit = form.querySelector("[type=submit]");
  const alert = form.querySelector("[role=alert]");
  const recovery = form.querySelector("[data-recovery]");
  const retryValidation = form.querySelector("[data-retry-validation]");
  const fields = form.elements;
  let current;
  let proposal;
  let pending;
  let timer;
  let loading = false;
  let stale = false;
  let retryBody = null;
  const submitLabel = submit.textContent;

  function showRecovery(retry = false) {
    recovery.hidden = false;
    retryValidation.hidden = !retry;
  }

  function hideRecovery() {
    recovery.hidden = true;
    retryValidation.hidden = true;
  }

  function lockInputs(locked) {
    fields.opening_amount.disabled = locked;
    fields.opening_date.disabled = locked;
  }

  function conflict(result) {
    stale = true;
    retryBody = null;
    lockInputs(false);
    invalidate();
    errors(result);
    showRecovery();
    document.dispatchEvent(new CustomEvent("account-opening-conflict", {
      detail: result.error || "Данные счёта изменились. Обнови страницу.",
    }));
  }

  function put(root, key, value) {
    root.querySelector(`[data-${key}]`).textContent = value;
  }

  function dateLabel(iso) {
    return iso.split("-").reverse().join(".");
  }

  function showAmounts(root, data) {
    showAccountFunding(root, data.funding);
    put(root, "old-date", dateLabel(data.old_date));
    put(root, "new-date", dateLabel(data.new_date));
    put(root, "old-amount", data.old_amount);
    put(root, "new-amount", data.new_amount);
    for (const key of ["total", "budget"]) {
      put(root, "before-" + key, data.before[key]);
      put(root, "after-" + key, data.after[key]);
    }
  }

  function errors(result) {
    const errors = result.errors || {};
    const fieldErrors = {};
    const general = [];
    for (const [name, messages] of Object.entries(errors)) {
      if (name === "opening_amount" || name === "opening_date") fieldErrors[name] = messages;
      else general.push(...messages.map(item => item.message));
    }
    form.dispatchEvent(new CustomEvent("field-errors", { detail: fieldErrors }));
    const message = result.error || general.join(" ");
    if (message) {
      alert.textContent = message;
      alert.hidden = false;
    }
  }

  function invalidate() {
    pending?.abort();
    clearTimeout(timer);
    proposal = null;
    submit.disabled = true;
    if (dialog.open) {
      dialog.querySelector("[data-gap-row]").hidden = true;
      dialog.querySelector("[data-gap-warning]").hidden = true;
      for (const key of ["new-date", "new-amount", "after-total", "after-budget", "after-assigned", "after-free", "after-gap"]) {
        put(dialog, key, "—");
      }
    }
  }

  async function preview() {
    invalidate();
    if (!dialog.open || !current || stale || retryBody || form.matches("[aria-busy=true]")) return;
    const request = new AbortController();
    pending = request;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        redirect: "error",
        signal: AbortSignal.any([request.signal, AbortSignal.timeout(10000)]),
      });
      const result = await response.json();
      if (request.signal.aborted || !dialog.open) return;
      if (response.status === 409) return conflict(result);
      if (!response.ok && response.status !== 422) throw new Error("Preview unavailable");
      errors(result);
      hideRecovery();
      if (!response.ok || !result.confirmation) return;
      proposal = result;
      showAmounts(dialog, result);
      submit.disabled = false;
    } catch {
      if (!request.signal.aborted && dialog.open) {
        errors({error: "Не удалось рассчитать изменения. Попробуй ещё раз."});
        showRecovery(true);
      }
    }
  }

  document.addEventListener("open-opening-correction", async ({ detail: record }) => {
    if (loading || dialog.open) return;
    loading = true;
    const edit = document.getElementById("create-account");
    const editForm = edit.querySelector("form");
    const trigger = edit.querySelector("[data-correction]");
    const editAlert = edit.querySelector("[role=alert]");
    trigger.disabled = true;
    try {
      const response = await fetch(record.openingUrl, {
        redirect: "error",
        signal: AbortSignal.timeout(10000),
      });
      const data = await response.json();
      if (!edit.open || editForm.elements.edit_token.value !== record.edit_token) return;
      if ([...editForm.querySelectorAll(fieldSelector)].some(isEdited)) {
        editAlert.textContent = "Сначала сохрани изменения счёта или отмени редактирование.";
        editAlert.hidden = false;
        return;
      }
      if (!response.ok || data.revision !== record.revision) {
        if (response.status === 409 || (response.ok && data.revision !== record.revision)) {
          document.dispatchEvent(new CustomEvent("account-opening-conflict", {
            detail: data.error || "Данные счёта изменились. Обнови данные.",
          }));
        } else {
          editAlert.textContent = data.error || "Не удалось открыть корректировку. Попробуй ещё раз.";
          editAlert.hidden = false;
        }
        return;
      }
      stale = false;
      retryBody = null;
      lockInputs(false);
      hideRecovery();
      current = data;
      form.action = record.openingUrl;
      fields.edit_token.value = data.edit_token;
      fields.opening_amount.value = data.opening_amount;
      form.classList.toggle("wide-opening-amount", fields.opening_amount.value.length > 12);
      fields.opening_date.value = data.opening_date;
      fields.opening_date.max = data.today;
      for (const field of [fields.opening_amount, fields.opening_date]) {
        field.dataset.initialValue = field.value;
      }
      const type = edit.querySelector("[name=account_type]").selectedOptions[0].textContent;
      for (const root of [dialog, confirm]) {
        put(root, "opening-name", data.name);
        put(root, "opening-balance", data.balance);
        const description = root.querySelector("[data-opening-description]");
        if (description) description.textContent = [record.fields.bank_name, type].filter(Boolean).join(" · ");
        const icon = root.querySelector("[data-opening-icon]");
        if (icon) icon.setAttribute("d", edit.querySelector(".icon-trigger path").getAttribute("d"));
        const picture = root.querySelector("[data-opening-picture]");
        const source = edit.querySelector(".account-preview .pic");
        for (const theme of ["light", "dark"]) {
          const property = "--" + theme + "-icon";
          picture.style.setProperty(property, source.style.getPropertyValue(property));
        }
        const marker = root.querySelector("[data-opening-default]");
        if (marker) marker.hidden = !record.fields.is_default;
        showAmounts(root, {
          old_date: data.opening_date, new_date: data.opening_date,
          old_amount: data.balance, new_amount: data.balance,
          before: data.before, after: data.before, funding: data.funding,
        });
      }
      errors({});
      dialog.showModal();
      fields.opening_amount.focus();
      preview();
    } catch {
      if (edit.open && editForm.elements.edit_token.value === record.edit_token) {
        editAlert.textContent = "Не удалось открыть корректировку. Попробуй ещё раз.";
        editAlert.hidden = false;
      }
    } finally {
      loading = false;
      if (edit.open && editForm.elements.edit_token.value === record.edit_token) trigger.disabled = false;
    }
  });

  form.addEventListener("input", () => {
    form.classList.toggle("wide-opening-amount", fields.opening_amount.value.length > 12);
    invalidate();
    if (!stale && !retryBody) timer = setTimeout(preview, 300);
  });
  retryValidation.addEventListener("click", preview);
  dialog.addEventListener("close", () => {
    invalidate();
    current = null;
    stale = false;
    retryBody = null;
    lockInputs(false);
    hideRecovery();
    submit.textContent = submitLabel;
  });

  async function save(confirmed) {
    if (!dialog.open || stale || form.matches("[aria-busy=true]")) return;
    form.setAttribute("aria-busy", "true");
    submit.disabled = true;
    hideRecovery();
    errors({});
    const body = retryBody ?? new FormData(form);
    if (!retryBody) body.set("confirmation", confirmed.confirmation);
    submit.textContent = "Сохранение…";
    lockInputs(true);
    let result;
    let status;
    try {
      const response = await fetch(form.action, {
        method: "POST", body, redirect: "error", signal: AbortSignal.timeout(15000),
      });
      status = response.status;
      result = await response.json();
      if (response.ok && result.message) {
        window.location.reload();
        return;
      }
    } catch {
      // The write may have committed; retry only the exact signed proposal.
    }
    form.removeAttribute("aria-busy");
    submit.textContent = submitLabel;
    if (status === 409 && result?.error) {
      conflict(result);
    } else if (status === 422 && result?.errors) {
      retryBody = null;
      lockInputs(false);
      invalidate();
      errors(result);
      showRecovery();
      form.querySelector("[aria-invalid=true]")?.focus();
    } else {
      retryBody = body;
      submit.disabled = false;
      submit.textContent = "Повторить";
      errors({error: "Ответ не получен. Повтори отправку или обнови данные, чтобы проверить остаток счёта."});
      showRecovery();
    }
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (submit.disabled || stale || form.matches("[aria-busy=true]")) return;
    if (retryBody) return void save();
    if (!proposal || confirm.open) return;
    const confirmed = proposal;
    showAmounts(confirm, confirmed);
    confirm.returnValue = "";
    confirm.addEventListener("close", () => {
      if (confirm.returnValue === "confirm") save(confirmed);
    }, { once: true });
    confirm.showModal();
  });
})();
