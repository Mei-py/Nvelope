const toast = document.querySelector(".toast");
let toastTimer;
function notifySuccess(message) {
  toast.querySelector("[role=status]").textContent = message;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 3000);
}

if (toast) {
  toast.querySelector("button").addEventListener("click", () => { toast.hidden = true; });
  const initial = toast.querySelector("[role=status]").textContent.trim();
  if (initial) notifySuccess(initial);
}

// Composite fields expose their confirmed value on the focusable trigger.
const fieldSelector = "input:not([type=hidden]), textarea, select:not([data-picker-navigation]), button[data-field-name]";

function isEdited(field) {
  if (field.hasAttribute("data-initial-value")) {
    if (field.type === "checkbox" || field.type === "radio") {
      return String(field.checked) !== field.dataset.initialValue;
    }
    return field.value !== field.dataset.initialValue;
  }
  if (field.type === "checkbox" || field.type === "radio") {
    return field.checked !== field.defaultChecked;
  }
  if (field instanceof HTMLSelectElement) {
    const options = [...field.options];
    if (!field.multiple && !options.some(option => option.defaultSelected)) {
      return field.selectedIndex !== options.findIndex(option => !option.disabled);
    }
    return options.some(option => option.selected !== option.defaultSelected);
  }
  return field.value !== field.defaultValue;
}

for (const trigger of document.querySelectorAll("[data-open-dialog]")) {
  const dialog = document.getElementById(trigger.dataset.openDialog);
  if (!dialog?.showModal) continue;
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.addEventListener("click", (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    dialog.showModal();
    dialog.querySelector(fieldSelector)?.focus();
  });
}

const discardDialog = document.querySelector("#discard-dialog");
let discardAction = null;

if (discardDialog) {
  // Resolve the decision before the browser queues its asynchronous close event.
  // A canceled confirmation may be reopened before that event is delivered.
  discardDialog.addEventListener("submit", (event) => {
    if (!discardAction) return;
    event.preventDefault();
    const action = discardAction;
    discardAction = null;
    const confirmed = event.submitter?.value === "confirm";
    discardDialog.close(confirmed ? "confirm" : "cancel");
    if (confirmed) action();
  });
  discardDialog.addEventListener("cancel", () => { discardAction = null; });
}

function confirmDiscard(action) {
  if (discardDialog.open) return;
  discardAction = action;
  discardDialog.returnValue = "";
  discardDialog.showModal();
}

function dismiss(dialog) {
  const form = dialog.querySelector("[data-save]");
  if (!form) {
    if (dialog === discardDialog) discardAction = null;
    return dialog.close("cancel");
  }
  if (form.matches("[aria-busy=true]")) return;
  const dirty = [...form.querySelectorAll(fieldSelector)].some(isEdited);
  if (!dirty) return dialog.close();
  confirmDiscard(() => dialog.close());
}

for (const dialog of document.querySelectorAll(".modal")) {
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    dismiss(dialog);
  });
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog || event.target.closest("[data-close]")) dismiss(dialog);
  });
}

for (const form of document.querySelectorAll(".modal [data-save]")) {
  const dialog = form.closest("dialog");
  const submit = form.querySelector("[type=submit]");
  const submitLabel = submit.textContent;
  const alert = form.querySelector("[role=alert]");
  const fields = form.querySelectorAll(fieldSelector);
  const fieldErrors = new Map();

  function clearErrors() {
    alert.hidden = true;
    alert.textContent = "";
    if (!form.hasAttribute("data-custom-submit")) submit.textContent = submitLabel;
    for (const [field, error] of fieldErrors) {
      field.removeAttribute("aria-invalid");
      const ids = field.getAttribute("aria-describedby").split(" ").filter(id => id !== error.id);
      if (ids.length) field.setAttribute("aria-describedby", ids.join(" "));
      else field.removeAttribute("aria-describedby");
      error.remove();
    }
    fieldErrors.clear();
  }

  function showErrors(errors) {
    const radioErrors = new Map();
    for (const field of fields) {
      const name = field.dataset.fieldName || field.name;
      if (!errors[name]?.length) continue;
      let error = radioErrors.get(name);
      if (!error) {
        error = document.createElement("p");
        error.id = field.id + "_error";
        error.className = "errorlist";
        error.textContent = errors[name].map(item => item.message).join(" ");
        if (field.type === "radio") {
          radioErrors.set(name, error);
          (field.closest("fieldset") || field.closest(".palette-wrap") || field.parentElement).after(error);
        } else {
          (field.closest(".field, .choice") || field.parentElement).append(error);
        }
      }
      fieldErrors.set(field, error);
      field.setAttribute("aria-invalid", "true");
      const hints = field.getAttribute("aria-describedby") || "";
      field.setAttribute("aria-describedby", (hints + " " + error.id).trim());
    }
    const first = form.querySelector("[aria-invalid=true]");
    if (!first) throw new Error("Unrecognized validation error");
    return first;
  }

  // Live validation uses the same accessible error markup without moving focus.
  form.addEventListener("field-errors", ({ detail }) => {
    clearErrors();
    if (Object.keys(detail).length) showErrors(detail);
  });

  dialog.addEventListener("close", () => {
    form.reset();
    clearErrors();
    form.querySelector(".modal-body").scrollTop = 0;
  });

  if (form.hasAttribute("data-custom-submit")) continue;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (submit.disabled) return;
    clearErrors();
    const body = new FormData(form);
    form.setAttribute("aria-busy", "true");
    const enabled = form.querySelectorAll(":is(button, input:not([type=hidden]), textarea, select):enabled");
    for (const control of enabled) control.disabled = true;
    submit.textContent = "Сохранение…";
    let invalid;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body,
        redirect: "error",
        signal: AbortSignal.timeout(15000),
      });
      const result = await response.json();
      if (response.status === 422) {
        invalid = showErrors(result.errors);
      } else if (response.status === 200 && typeof result.message === "string") {
        dialog.close();
        notifySuccess(result.message);
      } else {
        throw new Error("Unexpected save response");
      }
    } catch (error) {
      alert.textContent = error.name === "TimeoutError" && form.elements.namedItem("new_password1")
        ? "Сервер не ответил вовремя. Пароль мог измениться. Проверьте вход с новым паролем."
        : "Не удалось подтвердить сохранение. Проверьте соединение и попробуйте ещё раз.";
      alert.hidden = false;
      alert.scrollIntoView({ block: "nearest" });
    } finally {
      form.removeAttribute("aria-busy");
      for (const control of enabled) control.disabled = false;
      invalid?.focus();
      submit.textContent = alert.hidden ? submitLabel : "Повторить";
    }
  });
}
