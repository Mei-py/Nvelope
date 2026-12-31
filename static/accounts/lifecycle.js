(() => {
  const dialog = document.getElementById("account-lifecycle");
  const form = dialog.querySelector("form");
  const title = dialog.querySelector("h2");
  const account = dialog.querySelector("#lifecycle-account");
  const description = dialog.querySelector("#lifecycle-description");
  const error = dialog.querySelector("[role=alert]");
  const submit = form.querySelector("[type=submit]");
  const cancel = form.querySelector(".modal-footer [data-close]");
  const replacement = form.elements.replacement_id;
  const rename = form.elements.namedItem("name");
  const actions = {
    archive: {
      title: "Архивировать счёт?", button: "В архив",
      path: "M3 4h18l2 5H1zM3 9v10q0 2 2 2h14q2 0 2-2V9M10 13h4",
      description: "Счёт исчезнет из списка активных. История операций сохранится.",
    },
    delete: {
      title: "Удалить счёт?", button: "Удалить",
      path: "M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7",
      description: "По счёту нет операций. После удаления восстановить его будет нельзя.",
    },
    restore: {
      title: "Восстановить счёт?", button: "Восстановить",
      path: "M3 3v6h6M3 9a9 9 0 1 1 2 10",
      description: "Счёт снова появится в списке активных. История и настройки сохранятся.",
    },
  };
  const stale = "Счета изменились. Обнови страницу и проверь данные.";
  let pending;
  let current;
  let saving = false;

  function showError(text) {
    error.textContent = text;
    error.hidden = false;
    error.scrollIntoView({block: "nearest"});
  }

  function showField(control, visible) {
    control.closest(".field").hidden = !visible;
    control.disabled = !visible;
  }

  async function open({url, action, revision}) {
    if (dialog.open) return;
    pending?.abort();
    const controller = new AbortController();
    pending = controller;
    current = null;
    form.reset();
    showAccountFunding(dialog, null);
    showField(replacement, false);
    showField(rename, false);
    account.hidden = error.hidden = submit.hidden = submit.disabled = true;
    dialog.dataset.action = action;
    const labels = actions[action];
    title.textContent = labels.title;
    submit.classList.toggle("btn-delete", action === "delete");
    submit.textContent = labels.button;
    cancel.textContent = "Отмена";
    dialog.querySelector(".lifecycle-symbol path").setAttribute("d", labels.path);
    description.textContent = "Загружаем данные…";
    dialog.showModal();
    try {
      const response = await fetch(url, {
        redirect: "error", signal: AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]),
      });
      if (!response.ok) throw new Error();
      const state = await response.json();
      if (pending !== controller || controller.signal.aborted || !dialog.open) return;
      if (state.revision !== revision || state.action !== action) {
        description.textContent = stale;
        return;
      }
      account.querySelector("strong").textContent = state.name;
      account.querySelector("path").setAttribute("d", state.icon_path);
      account.style.setProperty("--light-icon", state.color_light);
      account.style.setProperty("--dark-icon", state.color_dark);
      account.hidden = false;
      description.textContent = state.blocked || labels.description;
      if (state.blocked) {
        title.textContent = "Сначала обнули баланс";
        cancel.textContent = "Понятно";
        return;
      }
      if (action === "delete" && Number(state.amount) !== 0) {
        description.textContent = "Вместе со счётом будет удалён начальный остаток " +
          state.amount_label + ". Восстановить счёт будет нельзя.";
      }
      replacement.replaceChildren(new Option("Выбери счёт", ""));
      for (const choice of state.replacement_choices) replacement.add(new Option(choice.name, choice.id));
      showField(replacement, state.replacement_choices.length > 0);
      showField(rename, state.name_conflict);
      showAccountFunding(dialog, state.funding);
      current = {url, action, revision, funding: state.funding};
      submit.hidden = submit.disabled = false;
      if (!replacement.disabled) replacement.focus();
      if (!rename.disabled) rename.focus();
      const warning = dialog.querySelector("[data-gap-warning]");
      if (!warning.hidden) warning.scrollIntoView({block: "nearest"});
    } catch {
      if (pending === controller && !controller.signal.aborted) description.textContent = "Не удалось открыть счёт. Обнови страницу.";
    }
  }

  dialog.addEventListener("close", () => {
    if (dialog.open) return;
    pending?.abort();
    current = null;
  });
  // Keep the result of a pending write visible even on Escape or a backdrop click.
  for (const type of ["click", "cancel"]) {
    dialog.addEventListener(type, event => {
      if (!saving) return;
      event.preventDefault();
      event.stopImmediatePropagation();
    }, true);
  }
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (!current || saving || submit.disabled) return;
    const body = new FormData(form);
    body.set("action", current.action);
    body.set("revision", current.revision);
    saving = true;
    error.hidden = true;
    form.setAttribute("aria-busy", "true");
    const enabled = [...form.querySelectorAll("button:enabled, select:enabled, input:enabled")];
    enabled.forEach(control => { control.disabled = true; });
    async function send() {
      const response = await fetch(current.url, {
        method: "POST", body, redirect: "error", signal: AbortSignal.timeout(15000),
      });
      const result = await response.json();
      if (!response.ok) {
        showError(result.error || stale);
        if (response.status !== 422) current = null;
        return null;
      }
      return result;
    }
    try {
      const preview = await send();
      if (!preview) return;
      if (!preview.confirmation) throw new Error();
      if (!preview.funding || JSON.stringify(preview.funding) !== JSON.stringify(current.funding)) {
        current = null;
        showError(stale);
        return;
      }
      body.set("confirmation", preview.confirmation);
      const result = await send();
      if (result?.ok) {
        if (current.action === "restore" && "BroadcastChannel" in window) {
          const channel = new BroadcastChannel("nvelope-account-restored");
          channel.postMessage("refresh");
          channel.close();
        }
        current = null;
        window.location.reload();
      }
    } catch {
      current = null;
      showError("Ответ не получен. Обнови страницу и проверь состояние счёта.");
    } finally {
      saving = false;
      form.removeAttribute("aria-busy");
      enabled.forEach(control => { control.disabled = false; });
      submit.disabled = !current;
    }
  });
  document.addEventListener("remove-account", event => open(event.detail));
  for (const button of document.querySelectorAll("[data-lifecycle-url]")) {
    button.disabled = false;
    button.addEventListener("click", () => open({
      url: button.dataset.lifecycleUrl, action: "restore", revision: dialog.dataset.revision,
    }));
  }
})();
