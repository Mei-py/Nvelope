function setupEnvelopeLifecycle(page, request, errorMessage, copyIcon, rub) {
  const dialog = document.getElementById("envelope-lifecycle");
  const find = selector => dialog.querySelector(selector);
  const form = find("form");
  const submit = find("[type=submit]");
  const input = find("[name=name]");
  const alert = find("[role=alert]");
  const status = find("[role=status]");
  const message = find("#envelope-action-message");
  const hint = find("[data-action-hint]");
  const actions = {
    archive: {
      title: "В архив?", button: "В архив",
      message: "Конверт исчезнет из активных и избранного.",
      hint: "История и оформление сохранятся. Конверт можно восстановить.",
    },
    restore: {
      title: "Восстановить конверт?", button: "Восстановить",
      message: "Конверт вернётся в активные с нулевым остатком. История и оформление сохранятся.",
      hint: "Категории сохранятся. В избранное можно добавить заново.",
    },
    delete: {
      title: "Удалить конверт?", button: "Удалить",
      message: "У конверта нет движений и связей с планами. После удаления восстановить его будет нельзя.",
    },
  };
  let preview, proposal;
  const busy = () => form.getAttribute("aria-busy") === "true";

  function showError(error) {
    alert.hidden = false;
    alert.textContent = errorMessage(error);
    if (error.fields?.name) {
      input.setAttribute("aria-invalid", "true");
      input.focus();
    }
    alert.scrollIntoView({block: "nearest"});
  }

  input.addEventListener("input", () => {
    input.removeAttribute("aria-invalid");
    alert.hidden = true;
    submit.disabled = !input.value.trim();
  });

  // Dismissing a preview is safe. Once submitted, wait for the definitive response.
  for (const event of ["click", "cancel"]) {
    dialog.addEventListener(event, e => {
      if (busy() && (event === "cancel" || e.target === dialog || e.target.closest("[data-close]"))) {
        e.preventDefault();
        e.stopImmediatePropagation();
      }
    });
  }
  dialog.addEventListener("close", () => {
    if (!dialog.open) preview?.abort();
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (busy() || submit.disabled || !proposal) return;
    const {url, body, confirmation, nameConflict} = proposal;
    alert.hidden = true;
    form.setAttribute("aria-busy", "true");
    for (const button of form.querySelectorAll("button")) button.disabled = true;
    input.readOnly = true;
    let committing = false;
    try {
      // The token must bind the exact replacement name, even after an invalid attempt.
      let token = confirmation;
      if (nameConflict) {
        body.set("name", input.value);
        token = (await request(url, body)).confirmation;
      }
      if (!token) throw new Error();
      body.set("confirmation", token);
      committing = true;
      const result = await request(url, body);
      if (!result.success) throw new Error();
      window.location.reload();
    } catch (error) {
      body.delete("confirmation");
      form.removeAttribute("aria-busy");
      for (const button of form.querySelectorAll("[data-close]")) button.disabled = false;
      input.readOnly = false;
      if (error.fields?.name || (!committing && !error.fields && error.cause !== 404)) {
        submit.disabled = false;
      } else {
        input.disabled = true;
      }
      showError(error);
      if (committing && !error.fields && error.cause !== 404) {
        alert.textContent = "Не удалось подтвердить результат. Обнови страницу перед повторной попыткой.";
      }
    }
  });

  return async (action, url, card, dirty = false) => {
    if (dialog.open) return;
    const copy = actions[action];
    preview?.abort();
    preview = new AbortController();
    const {signal} = preview;
    proposal = null;
    input.value = "";
    input.removeAttribute("aria-invalid");
    input.disabled = input.closest(".field").hidden = true;
    find("#envelope-action-title").textContent = copy.title;
    find(".envelope-incoming").hidden = true;
    find("[data-unsaved]").hidden = true;
    message.hidden = hint.hidden = alert.hidden = true;
    status.hidden = false;
    submit.disabled = true;
    submit.textContent = copy.button;
    submit.classList.toggle("btn-delete", action === "delete");
    dialog.showModal();
    find(".modal-body").scrollTop = 0;
    const body = new FormData(form);
    body.set("action", action);
    body.set("revision", page.dataset.revision);
    try {
      const result = await request(url, body, signal);
      if (signal.aborted || !dialog.open) return;
      const {envelope, confirmation, name_conflict: nameConflict} = result;
      proposal = {url, body, confirmation, nameConflict};
      status.hidden = true;
      find(".envelope-incoming").hidden = false;
      copyIcon(card, dialog);
      find("#envelope-action-name").textContent = envelope.name;
      find("[data-balance]").textContent = rub(envelope.balance);
      message.textContent = copy.message;
      message.hidden = false;
      hint.textContent = (copy.hint || "") + (result.unlink_bills
        ? " Платежи будут отвязаны. История оплат сохранится." : "");
      hint.hidden = !hint.textContent;
      find("[data-unsaved]").hidden = !dirty;
      if (nameConflict) {
        find("#envelope-name-conflict").textContent = "Название «" + envelope.name + "» уже занято.";
        input.disabled = input.closest(".field").hidden = false;
        input.focus();
      } else {
        submit.disabled = !confirmation;
      }
    } catch (error) {
      if (signal.aborted || !dialog.open) return;
      status.hidden = true;
      showError(error);
    }
  };
}
