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

  function showCoverage(coverage) {
    const section = find("[data-correction-coverage]");
    if (!section) return;
    section.hidden = !coverage;
    if (!coverage) {
      for (const radio of section.querySelectorAll("input")) radio.checked = false;
      return;
    }
    const {needed, available, applied, choice} = coverage;
    const canCover = !/^0(?:\.0+)?$/.test(available);
    section.querySelector("[data-needed]").textContent = money.format(needed) + " ₽";
    section.querySelector("[data-available]").textContent = money.format(available) + " ₽";
    section.querySelector(".coverage-pick").hidden = !canCover;
    for (const radio of section.querySelectorAll("input")) radio.checked = radio.value === choice;
    const result = section.querySelector("[data-coverage-result]");
    if (choice === "custom") result.textContent = "Покрывается " + money.format(applied) + " ₽.";
    else if (choice === "free") result.textContent = "Из свободных возьмём " + money.format(applied) + " ₽.";
    else result.textContent = canCover ? "Оставим дефицит в конверте." : "Дефицит можно закрыть позже.";
  }

  function showReceipt(plan) {
    const section = find("[data-receipt-funding]");
    if (!section) return;
    section.hidden = !plan;
    const items = find("[data-receipt-items]");
    const extra = find("[data-receipt-protected]");
    const protectedItems = find("[data-protected-items]");
    const warning = find("[data-receipt-warning]");
    warning.replaceChildren();
    warning.hidden = true;
    extra.open = false;
    extra.hidden = true;
    protectedItems.replaceChildren();
    items.replaceChildren();
    if (!plan) return;
    const release = plan.mode === "release";
    section.classList.toggle("funding-warning", release);
    find("#receipt-instructions").textContent = release
      ? "Нужно освободить из конвертов" : "Можно вернуть в конверты";
    find("[data-receipt-limit]").textContent = money.format(plan.limit) + " ₽";
    const template = find("[data-receipt-template]");
    for (const item of plan.items) {
      const field = template.content.cloneNode(true);
      const label = field.querySelector("label");
      const input = field.querySelector("input");
      label.htmlFor = input.id = "receipt-envelope-" + item.id;
      input.dataset.receiptId = item.id;
      input.dataset.maximum = item.maximum;
      if (!/^0(?:\.0+)?$/.test(item.amount)) input.value = item.amount.replace(".", ",");
      label.textContent = item.name + (item.required ? " · обязательный" : item.reserve ? " · резервный" : "") +
        " · до " + money.format(item.maximum) + " ₽";
      if (release && (item.required || item.reserve)) {
        extra.hidden = false;
        protectedItems.append(field);
        if (input.value) {
          extra.open = true;
          warning.hidden = false;
          const message = document.createElement("div");
          message.textContent = "В конверте «" + item.name + "» останется " +
            money.format(item.after) + (item.required
              ? " ₽. Проверь, хватит ли на обязательный платёж."
              : " ₽. Проверь, достаточно ли этого резерва.");
          warning.append(message);
        }
      } else items.append(field);
    }
    find("[data-receipt-restore]").hidden = release || plan.items.length !== 1;
    find("[data-receipt-keep]").hidden = release;
    find("[data-receipt-apply]").hidden = plan.ready;
    const status = find("[data-receipt-status]");
    if (!plan.ready) {
      status.textContent = "Укажи, сколько взять из конвертов, и нажми «Пересчитать».";
    } else if (release) {
      status.textContent = "Проверь остатки перед подтверждением.";
    } else if (plan.items.some(item => !/^0(?:\.0+)?$/.test(item.amount))) {
      status.textContent = "Проверь суммы возврата перед подтверждением.";
    } else {
      status.textContent = "Сейчас возврат не выбран. Для частичного возврата укажи сумму.";
    }
  }

  function renderImpact(data, deleting) {
    const bill = find("[data-bill-impact]");
    if (bill) {
      bill.hidden = !data.payment;
      find("[data-bill-unlinked]").hidden = !data.payment?.removed;
      showBillDifference(find("[data-bill-difference]"), data.payment, expenseDisplay().formatMoney);
    }
    showCoverage(deleting ? null : data.coverage);
    showReceipt(deleting ? null : data.receipt_funding);
    find(".transfer-preview").hidden = false;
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
        if (value === null) {
          cell.textContent = "—";
          continue;
        }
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
    find("[data-required-fee]").hidden = !data.required_fee;
    find("[data-negative]").hidden = !data.overdraft;
    find("[name=confirm_overdraft]").checked = false;
  }

  function bindEditor(trigger, form) {
    const title = find("h2");
    const details = find("[data-details]");
    const editor = find("[data-editor]");
    const fee = form.elements.fee;
    if (fee) {
      fee.addEventListener("input", () => {
        const empty = !fee.value.trim();
        find("[data-fee-source]").hidden = empty;
        form.elements.fee_envelope_id.disabled = empty;
      });
    }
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
    const receipt = find("[data-receipt-funding]");
    const chooseSources = find("[data-open-coverage]");
    let plan;
    let contributions;
    const original = title.textContent;
    let editing = !trigger.hasAttribute("data-home-operation");
    let confirmation;

    function changeStage(deleting = false, preview = false) {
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
      if (review.hidden) return dismiss(dialog);
      confirmation = null;
      contributions = plan = null;
      if (chooseSources) chooseSources.hidden = true;
      showCoverage(null);
      for (const radio of form.querySelectorAll("[name=remainder]")) radio.checked = false;
      showReceipt(null);
      submit.disabled = false;
      overdraft.checked = false;
      changeStage();
    }

    function warn(message) {
      error.textContent = message;
      error.hidden = false;
      error.focus();
    }

    function invalidateReview() {
      confirmation = null;
      submit.disabled = true;
      overdraft.checked = false;
      find(".transfer-preview").hidden = true;
    }

    function payload(deleting) {
      const body = new FormData(form);
      body.set("action", deleting ? "delete" : "edit");
      if (deleting) {
        // Deletion uses only saved values, even when the editor contains an invalid draft.
        body.delete("coverage");
        body.delete("remainder");
        for (const field of editor.querySelectorAll("[name]")) body.delete(field.name);
      } else {
        if (contributions) writeCoverage(body, contributions);
        if (receipt && !receipt.hidden) {
          const amounts = {};
          for (const field of receipt.querySelectorAll("[data-receipt-id]")) {
            const value = field.value.trim().replace(",", ".");
            if (value && !/^0(?:\.0+)?$/.test(value)) amounts[field.dataset.receiptId] = value;
          }
          if (Object.keys(amounts).length) body.set("receipt_amounts", JSON.stringify(amounts));
        }
        const clock = form.elements.effective_time;
        if (clock && clock.value === clock.defaultValue) body.set(clock.name, clock.dataset.original);
      }
      return body;
    }

    async function send(deleting, refresh = false) {
      if (form.inert || (submit.disabled && !refresh)) return;
      if (refresh) {
        invalidateReview();
        if (receipt) {
          find("[data-receipt-apply]").hidden = false;
          find("[data-receipt-status]").textContent = "Проверка…";
        } else find("[data-coverage-result]").textContent = "Проверка…";
      }
      if (confirmation && !find("[data-negative]").hidden && !overdraft.checked) {
        warn("Подтвердите отрицательный баланс.");
        overdraft.focus();
        return;
      }
      if (!confirmation && !deleting && !form.reportValidity()) return;
      const body = payload(deleting);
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
        if (!error.hidden) {
          if (refresh) find(receipt ? "[data-receipt-status]" : "[data-coverage-result]").textContent = "";
          error.focus();
        }
      }
      if (!data.saved) {
        renderImpact(data, deleting);
        plan = data.sources;
        if (chooseSources) {
          chooseSources.hidden = !plan?.items.length;
          chooseSources.textContent = plan?.mode === "return" ? "Изменить возврат"
            : contributions ? "Изменить распределение" : "Выбрать источники";
        }
        confirmation = data.confirmation;
        submit.disabled = !confirmation || data.receipt_funding?.ready === false ||
          data.payment?.ready === false || plan?.ready === false;
        if (!refresh) changeStage(deleting, true);
        else if (receipt) {
          if (!find("[data-receipt-warning]").hidden) find("[data-receipt-warning]").focus();
          else if (submit.disabled) receipt.querySelector("[data-receipt-items] input, summary")?.focus();
          else find("[data-impact]").focus();
        } else if (contributions) chooseSources.focus();
        else find("input[name=coverage]:checked")?.focus();
        return;
      }
      dialog.close();
      offerBalanceCheck(data.reconcile_accounts, Boolean(home));
      const correction = {deleted: deleting, reconcile: data.reconcile && !data.reconcile_accounts?.length};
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
    find("[data-bill-impact]")?.addEventListener("change", () => send(false, true));
    find("[data-correction-coverage]")?.addEventListener("change", () => {
      contributions = null;
      send(false, true);
    });
    chooseSources?.addEventListener("click", () => {
      openCoveragePicker({
        plan, amount: form.elements.amount.value, url: form.action,
        payload: () => payload(false), acknowledged: contributions?.acknowledged,
        apply(selection) {
          contributions = selection;
          if (!selection) form.elements.coverage.value = "later";
          send(false, true);
        },
      });
    });
    if (receipt) {
      receipt.addEventListener("input", () => {
        invalidateReview();
        find("[data-receipt-warning]").hidden = true;
        error.hidden = true;
        find("[data-receipt-apply]").hidden = false;
        find("[data-receipt-status]").textContent = "Пересчитай остатки перед подтверждением.";
      });
      receipt.addEventListener("keydown", event => {
        if (event.key === "Enter" && event.target.matches("input")) {
          event.preventDefault();
          send(false, true);
        }
      });
      find("[data-receipt-apply]").addEventListener("click", () => send(false, true));
      find("[data-receipt-keep]").addEventListener("click", () => {
        for (const input of receipt.querySelectorAll("input")) input.value = "";
        send(false, true);
      });
      find("[data-receipt-restore]").addEventListener("click", () => {
        const input = receipt.querySelector("input");
        input.value = input.dataset.maximum;
        send(false, true);
      });
    }
    form.addEventListener("submit", event => {
      event.preventDefault();
      send(confirmation && !find("[data-deleting]").hidden);
    });
    const interceptCancel = event => {
      if (review.hidden || form.inert) return;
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
