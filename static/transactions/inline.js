(() => {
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
    if (detail.kind === "account") return create(document.getElementById("create-account"), detail);
    const items = detail.kind === "category" ? detail.draft.categories : detail.draft.sources;
    return openEditor(detail.kind, parent, {...detail, items});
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
