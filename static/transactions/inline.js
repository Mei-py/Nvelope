(() => {
  const purchase = document.getElementById("expense-dialog");
  const receipt = document.getElementById("missing-income");
  const form = receipt.querySelector("form");
  const fields = form.elements;
  const search = form.querySelector("[type=search]");
  const submit = form.querySelector("[type=submit]");
  const alert = form.querySelector("[role=alert]");
  let context, draft, retry;

  function report(dialog, message) {
    const error = dialog === receipt ? alert : dialog.querySelector("#expense-error");
    error.textContent = message;
    error.hidden = false;
    error.scrollIntoView({ block: "nearest" });
  }

  function create(dialog, detail) {
    dialog.dispatchEvent(new CustomEvent("create-inline", {detail}));
  }

  async function getDraft(url) {
    const response = await fetch(url, {
      redirect: "error", cache: "no-store", signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error("Cannot load draft");
    return response.json();
  }

  async function openEditor(kind, parent, detail) {
    const editor = document.getElementById(kind + "-dialog");
    const trigger = document.activeElement;
    try {
      trigger.disabled = true;
      const data = await getDraft(editor.querySelector("form").action);
      if (parent.open && !editor.open && !parent.querySelector("[aria-busy=true]")) {
        trigger.disabled = false;
        trigger.focus();
        create(editor, {...detail, data});
      }
    } catch {
      report(parent, "Не удалось открыть форму. Попробуй ещё раз.");
    } finally {
      trigger.disabled = false;
    }
  }

  function sources(selected = "") {
    const list = fields.income_source_id;
    list.replaceChildren(new Option("Без источника", ""));
    for (const item of draft.sources) {
      if (item.name.toLowerCase().includes(search.value.trim().toLowerCase())) {
        list.add(new Option(item.name, item.id));
      }
    }
    list.value = selected;
  }

  function refresh(data, account, source) {
    draft = data;
    fields.effective_date.max = draft.effective_date;
    fields.account_id.replaceChildren(new Option("Выбери счёт", ""));
    for (const item of draft.accounts) fields.account_id.add(new Option(item.name, item.id));
    fields.account_id.value = account;
    sources(source);
  }

  document.addEventListener("expense:create", ({detail}) => {
    if (detail.kind === "account") return create(document.getElementById("create-account"), detail);
    if (detail.kind === "category") {
      return openEditor("category", purchase, {...detail, items: detail.draft.categories});
    }
    context = detail;
    retry = null;
    submit.textContent = "Сохранить";
    alert.hidden = true;
    fields.effective_date.defaultValue = fields.effective_date.value = detail.date;
    fields.effective_time.value = "";
    refresh(detail.draft, detail.accountId);
    fields.account_id.selectedOptions[0].defaultSelected = true;
    receipt.showModal();
    fields.amount.focus();
  });

  search.addEventListener("input", () => sources());
  form.querySelector("[data-new-source]").addEventListener("click", () => {
    openEditor("source", receipt, {
      search: search.value, items: draft.sources,
      async done(id) {
        freeze(true);
        try {
          const data = await getDraft(purchase.querySelector("form").action);
          if (!receipt.open) return;
          search.value = "";
          refresh(data, fields.account_id.value, id);
          context.done();
        } catch {
          report(receipt, "Не удалось обновить источники. Проверь список перед сохранением.");
        } finally {
          freeze(false);
        }
      },
    });
  });

  const controls = [...form.querySelectorAll("input, select, button")];
  function freeze(busy) {
    form.setAttribute("aria-busy", String(busy));
    for (const control of controls) {
      control.disabled = busy || Boolean(retry && control !== submit && !control.hasAttribute("data-close"));
    }
  }

  receipt.addEventListener("close", () => {
    retry = null;
    freeze(false);
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (submit.disabled) return;
    const body = retry || new FormData(form);
    if (!retry) {
      body.set("revision", draft.revision);
      body.set("submission_key", draft.income_key);
    }
    freeze(true);
    alert.hidden = true;
    try {
      const response = await fetch(form.action, {
        method: "POST", body, redirect: "error", signal: AbortSignal.timeout(15000),
      });
      if (response.status === 403 || response.status === 404) {
        retry = null;
        submit.textContent = "Сохранить";
        if (response.status === 403) {
          report(receipt, "Доступ истёк. Войди снова и проверь данные.");
          return;
        }
        try {
          const data = await getDraft(purchase.querySelector("form").action);
          refresh(data, fields.account_id.value, fields.income_source_id.value);
          report(receipt, "Счёт или источник недоступны. Проверь обновлённый список.");
        } catch {
          report(receipt, "Не удалось обновить счета и источники. Проверь соединение.");
        }
        return;
      }
      const result = await response.json();
      if (response.status === 201 && result.id) {
        receipt.close();
        context.done(result.id);
        return;
      }
      if (!result.errors) throw new Error("Unconfirmed receipt");
      retry = null;
      submit.textContent = "Сохранить";
      if (result.draft) refresh(result.draft, fields.account_id.value, fields.income_source_id.value);
      report(receipt, Object.values(result.errors).flat().map(error => error.message).join(" "));
    } catch {
      retry = body;
      submit.textContent = "Повторить";
      report(receipt, "Сохранение не подтверждено. Повтори отправку, чтобы проверить результат.");
    } finally {
      freeze(false);
    }
  });
})();
