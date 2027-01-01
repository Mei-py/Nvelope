function offerBalanceCheck(accounts, reload = false) {
  if (!accounts?.length) return;
  if (reload) {
    // Keep only identifiers until the destination page reads fresh balances.
    history.replaceState({...history.state, checkIds: accounts.map(item => item.id)}, "");
    return;
  }
  const offer = document.querySelector("[data-overdraft-offer]");
  const template = offer.querySelector("template");
  offer.replaceChildren(template);
  for (const {id, name} of accounts) {
    const row = template.content.firstElementChild.cloneNode(true);
    row.querySelector("span").textContent = "На счёте «" + name + "» отрицательный остаток.";
    const link = row.querySelector("a");
    link.setAttribute("href", link.getAttribute("href") + "-" + id);
    const dismiss = () => {
      row.remove();
      offer.hidden = !offer.querySelector("a");
    };
    if (document.getElementById("reconciliation-dialog")) {
      link.addEventListener("click", event => {
        event.preventDefault();
        dismiss();
        document.dispatchEvent(new CustomEvent("reconcile-account", {detail: {accountId: id}}));
      });
    }
    row.querySelector("button").addEventListener("click", dismiss);
    offer.append(row);
  }
  offer.hidden = false;
  offer.scrollIntoView({block: "nearest"});
}

(() => {
  if (history.state?.checkIds) {
    const {checkIds, ...state} = history.state;
    history.replaceState(state, "");
    const offer = document.querySelector("[data-overdraft-offer]");
    fetch(offer.dataset.reviewUrl, {cache: "no-store", redirect: "error", signal: AbortSignal.timeout(15000)})
      .then(response => response.json())
      .then(({accounts}) => offerBalanceCheck(accounts.filter(item =>
        checkIds.includes(item.id) && item.balance.startsWith("-"))))
      .catch(() => { /* An optional suggestion must never retry the posted movement. */ });
  }
  const month = document.querySelector("form.month");
  let changed = false;
  if (month) {
    document.querySelector("[data-home-account]")?.addEventListener("click", () => {
      create(document.getElementById("create-account"), {
        standalone: true, date: month.dataset.today,
        revision: document.querySelector("[data-home-favorites]")?.dataset.revision ?? month.dataset.revision,
        done: () => location.reload(),
      });
    });
    const saved = history.state?.homeSaved;
    if (saved) {
      const state = {...history.state};
      delete state.homeSaved;
      history.replaceState(state, "");
      document.addEventListener("DOMContentLoaded", () => {
        notifySuccess(saved === "income" ? "Доход сохранён" : "Расход сохранён");
      });
    }
    // Restoration survives cancellation of the draft that opened the archive.
    document.addEventListener("account-available", () => { changed = true; });
    let movement;
    document.addEventListener("movement-saved", ({detail}) => {
      changed = true;
      movement = detail;
    });
    // Keep a pending expense or a repeat-entry draft open until the user finishes.
    const entries = document.querySelectorAll("#expense-dialog, #income-dialog, #transfer-dialog");
    for (const entry of entries) {
      entry.addEventListener("close", () => {
        if (!changed || Array.from(entries).some(dialog => dialog.open)) return;
        if (movement) history.replaceState({...history.state, homeSaved: movement}, "");
        location.reload();
      });
    }
  }

  document.addEventListener("reconciliation-entry", ({detail}) => {
    const entry = document.getElementById(detail.type + "-dialog");
    if (!entry || entry.open) return;
    let saved = false;
    const markSaved = () => { saved = true; };
    // Missing income inside an expense can commit even if the purchase is discarded.
    document.addEventListener("movement-saved", markSaved);
    entry.addEventListener("close", () => {
      document.removeEventListener("movement-saved", markSaved);
      document.dispatchEvent(new CustomEvent("reconciliation-return", {detail: {saved}}));
    }, {once: true});
    entry.dispatchEvent(new CustomEvent("open-for-reconciliation", {detail}));
  });

  function report(dialog, message) {
    const error = dialog.querySelector("#income-error, #expense-error");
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
    let data;
    detail.setLoading(true);
    try {
      data = await getDraft(editor.querySelector("form").action);
    } catch {
      // Restore the draft before reporting a failed request.
    } finally {
      detail.setLoading(false);
      trigger.focus();
    }
    if (!data) return report(parent, "Не удалось открыть форму. Попробуй ещё раз.");
    if (parent.open && !editor.open) create(editor, {...detail, data});
  }

  function openRelated(parent, detail) {
    // Both account and source creation survive cancellation of the parent entry.
    const onCreated = () => { changed = true; };
    if (detail.kind === "account") {
      return create(document.getElementById("create-account"), {
        ...detail, done(id) {
          onCreated();
          detail.done(id);
        },
      });
    }
    return openEditor(detail.kind, parent, {...detail, onCreated, items: detail.draft.sources});
  }

  document.addEventListener("expense:create", ({detail}) => {
    if (detail.kind === "income") {
      document.dispatchEvent(new CustomEvent("income:missing", {detail}));
      return;
    }
    openRelated(document.getElementById("expense-dialog"), detail);
  });
  document.addEventListener("income:create", ({detail}) => {
    openRelated(document.getElementById("income-dialog"), detail);
  });
})();
