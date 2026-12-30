(() => {
  const dialog = document.getElementById("operation-detail");
  const find = selector => dialog.querySelector(selector);
  const home = document.querySelector("form.month");
  const money = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 2});
  const month = new Intl.DateTimeFormat("ru-RU", {month: "long", year: "numeric"});

  function report({deleted, reconcile}) {
    notifySuccess(deleted ? "Операция удалена" : "Операция изменена");
    if (reconcile) document.getElementById("offer-reconciliation").showModal();
  }

  if (home && history.state?.correction) {
    const {correction, ...state} = history.state;
    history.replaceState(state, "");
    document.addEventListener("DOMContentLoaded", () => report(correction));
  }

  function renderImpact(data, deleting) {
    find("[data-deleting]").hidden = !deleting;
    find("[data-impact]").textContent = deleting ? "После удаления" : "После изменения";
    const body = find("tbody");
    body.replaceChildren();
    function addRow(label, before, after) {
      const row = body.insertRow();
      const name = document.createElement("th");
      name.scope = "row";
      name.textContent = label;
      row.append(name);
      for (const value of [before, after]) {
        const cell = row.insertCell();
        cell.textContent = money.format(value.replace(/\s/g, "").replace(",", ".") || "0") + " ₽";
        cell.classList.toggle("negative", value.startsWith("-"));
      }
    }
    if (!deleting) {
      const {amount, fee} = find("form").elements;
      addRow("Сумма", amount.defaultValue, amount.value);
      if (fee && (fee.defaultValue || fee.value)) addRow("Комиссия", fee.defaultValue, fee.value);
    }
    for (const balance of data.balances) addRow(balance.name, balance.before, balance.after);
    const months = find("[data-months]");
    months.hidden = !data.months.length;
    if (!months.hidden) {
      const affected = data.months.map(value => month.format(new Date(value + "-01T12:00")));
      months.textContent = "Изменятся итоги за " + affected.join(" и ");
    }
    find("[data-reconcile]").hidden = !data.reconcile;
    find("[data-negative]").hidden = !data.overdraft;
    find("[name=confirm_overdraft]").checked = false;
  }

  function bindEditor(trigger, form) {
    const title = find("h2");
    const details = find("[data-details]");
    const editor = find("[data-editor]");
    if (find("#correction-picker")) setupExpenseEnvelope(form, expenseDisplay());
    const { panel, showSettings } = setupMovementSettings(form);
    showSettings(Boolean(form.elements.comment.value.trim()));
    panel.addEventListener("invalid", () => showSettings(true), true);
    const review = find("[data-review]");
    const edit = find("[data-edit]");
    const remove = find("[data-delete]");
    const cancel = find("[data-cancel-edit]");
    const submit = find("[type=submit]");
    const error = find("[role=alert]");
    const overdraft = form.elements.confirm_overdraft;
    const original = title.textContent;
    let editing = !trigger.hasAttribute("data-home-operation");
    let confirmation;

    function changeStage(deleting = false) {
      const preview = Boolean(confirmation);
      title.textContent = preview ? (deleting ? "Удалить операцию?" : "Подтвердите изменения")
        : editing ? title.dataset.editorTitle : original;
      editor.hidden = !editing || preview;
      details.hidden = editing || preview;
      review.hidden = !preview;
      remove.hidden = preview;
      edit.hidden = editing || preview;
      cancel.hidden = !editing && !preview;
      submit.hidden = !editing && !preview;
      submit.textContent = !preview ? "Сохранить" : deleting ? "Удалить" : "Подтвердить";
      submit.classList.toggle("btn-delete", deleting);
      form.toggleAttribute("data-save", editing);
      error.hidden = true;
      find(".modal-body").scrollTop = 0;
      title.focus();
    }

    function back() {
      if (!confirmation) return dismiss(dialog);
      confirmation = null;
      overdraft.checked = false;
      changeStage();
    }

    function warn(message) {
      error.textContent = message;
      error.hidden = false;
      error.focus();
    }

    async function send(deleting) {
      if (form.inert) return;
      if (confirmation && !find("[data-negative]").hidden && !overdraft.checked) {
        warn("Подтвердите отрицательный баланс.");
        overdraft.focus();
        return;
      }
      if (!confirmation && !deleting && !form.reportValidity()) return;
      const body = new FormData(form);
      // Deletion uses only saved values, even when the editor contains an invalid draft.
      if (deleting) {
        for (const field of editor.querySelectorAll("[name]")) body.delete(field.name);
      } else {
        const clock = form.elements.effective_time;
        if (clock && clock.value === clock.defaultValue) body.set(clock.name, clock.dataset.original);
      }
      body.set("action", deleting ? "delete" : "edit");
      if (confirmation) body.set("confirmation", confirmation);
      error.hidden = true;
      if (deleting && !confirmation) remove.textContent = "Проверка…";
      form.inert = true;
      form.setAttribute("aria-busy", "true");
      form.setAttribute("data-save", "");
      let data;
      try {
        const response = await fetch(form.action, {
          method: "POST", body, redirect: "error", signal: AbortSignal.timeout(15000),
        });
        if (response.status === 403) return warn("Сессия истекла. Обновите страницу.");
        if (response.status === 404) return warn("Операция или выбранный счёт недоступны.");
        data = await response.json();
        if (!response.ok) return warn(data.error || "Проверьте данные операции.");
      } catch {
        return warn(confirmation
          ? "Сервер не подтвердил сохранение. Проверьте историю перед повторной попыткой."
          : "Не удалось проверить изменения. Повторите попытку.");
      } finally {
        remove.textContent = "Удалить";
        form.inert = false;
        form.removeAttribute("aria-busy");
        form.toggleAttribute("data-save", editing);
        if (!error.hidden) error.focus();
      }
      if (!data.saved) {
        renderImpact(data, deleting);
        confirmation = data.confirmation;
        changeStage(deleting);
        return;
      }
      dialog.close();
      const correction = {deleted: deleting, reconcile: data.reconcile};
      if (home) {
        history.replaceState({...history.state, correction}, "");
        location.reload();
      } else {
        document.dispatchEvent(new CustomEvent("operation-corrected", {detail: {trigger}}));
        report(correction);
      }
    }

    edit.addEventListener("click", () => {
      editing = true;
      changeStage();
    });
    cancel.addEventListener("click", back);
    remove.addEventListener("click", () => send(true));
    form.addEventListener("submit", event => {
      event.preventDefault();
      send(confirmation && !find("[data-deleting]").hidden);
    });
    const interceptCancel = event => {
      if (!confirmation || form.inert) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      back();
    };
    dialog.addEventListener("cancel", interceptCancel, true);
    dialog.addEventListener("close", () => {
      dialog.removeEventListener("cancel", interceptCancel, true);
    }, {once: true});
    changeStage();
  }

  let loading = false;
  document.addEventListener("click", async event => {
    const trigger = event.target.closest("[data-operation]");
    if (!trigger || loading || dialog.open) return;
    loading = true;
    trigger.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(trigger.dataset.operation, {
        redirect: "error", signal: AbortSignal.timeout(15000),
      });
      if (!response.ok) throw new Error();
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      const form = page.querySelector("form");
      if (!form || !trigger.isConnected || document.querySelector("dialog[open]")) return;
      dialog.replaceChildren(form);
      dialog.showModal();
      if (find("[data-editor]")) bindEditor(trigger, form);
    } catch {
      notifySuccess("Не удалось открыть операцию. Обновите страницу и повторите попытку.");
    } finally {
      loading = false;
      trigger.removeAttribute("aria-busy");
    }
  });
  dialog.addEventListener("close", () => {
    dialog.replaceChildren();
  });
})();
