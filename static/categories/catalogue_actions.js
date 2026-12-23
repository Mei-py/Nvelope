// Catalogue confirmations use the server's signed preview and never replay a write.
function showCatalogueRecovery(reason, message, refresh, returnFocus) {
  const dialog = document.getElementById("catalogue-recovery-dialog");
  if (!dialog?.showModal || dialog.open) return;
  const uncertain = reason === "uncertain";
  dialog.querySelector("h2").textContent = uncertain ? "Не удалось получить ответ" : "Данные бюджета изменились";
  dialog.querySelector("[data-recovery-heading]").textContent = uncertain ? "Введённые данные остались в форме" : "Изменения не сохранены";
  dialog.querySelector("[data-recovery-message]").textContent = message;
  dialog.querySelector("[data-recovery-note]").textContent = uncertain
    ? "Если изменение не сохранилось, отправь его снова после проверки. При обновлении правки будут потеряны."
    : "При обновлении правки будут потеряны. Проверь актуальные данные перед повторным подтверждением.";
  dialog.querySelector("[data-recovery-refresh]").textContent = uncertain ? "Проверить список" : "Обновить данные";
  dialog.returnValue = "";
  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "refresh") refresh();
    else returnFocus?.focus();
  }, { once: true });
  dialog.showModal();
}

(() => {
  const dialog = document.getElementById("catalogue-action-dialog");
  if (!dialog?.showModal) return;
  const form = dialog.querySelector("form");
  const title = dialog.querySelector("h2");
  const content = form.querySelector("[data-action-content]");
  const alert = form.querySelector("[role=alert]");
  const submit = form.querySelector("button[type=submit]");
  const cancel = form.querySelector("[data-action-cancel]");
  const dismissButton = form.querySelector("[data-action-dismiss]");
  const refresh = form.querySelector("[data-action-refresh]");
  const discard = document.getElementById("discard-dialog");
  const pageRevision = document.querySelector("[data-catalogue-revision]").dataset.catalogueRevision;
  const iconPaths = new Map([...document.querySelectorAll("#category-form [data-icon]")].map(button => [button.dataset.icon, button.querySelector("path")]));
  const palette = new Map([...document.querySelectorAll("#category-form input[name=color_id]")].map(input => [input.value, input.closest(".swatch")]));
  const archives = [...document.querySelectorAll(".catalogue-archive-details")];
  const actions = { archive: "В архив", restore: "Восстановить", delete: "Удалить" };
  let state = null;
  let busy = false;

  // Restore expanded archives after a confirmed write, without storing catalogue data.
  for (const archive of archives) archive.open = (history.state?.catalogueArchives || []).includes(archive.id);
  if (history.state?.catalogueArchives) history.replaceState({ ...history.state, catalogueArchives: null }, "");

  function reload(affected = false) {
    const expanded = archives.filter(archive => archive.open).map(archive => archive.id);
    if (affected && state) {
      const id = state.record === "source" ? "income-archive" : "category-archive";
      if (!expanded.includes(id)) expanded.push(id);
    }
    history.replaceState({ ...history.state, catalogueArchives: expanded }, "");
    location.reload();
  }

  function node(tag, text = "", className = "") {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = className;
    return element;
  }

  function symbol(id) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(svg.namespaceURI, "use");
    use.setAttribute("href", `#${id}`);
    svg.append(use);
    return svg;
  }

  function icon(entry) {
    const element = node("span", "", "catalogue-icon");
    element.setAttribute("aria-hidden", "true");
    const color = palette.get(entry.color_id);
    if (color) {
      for (const theme of ["light", "dark"]) {
        const shade = part => color.style.getPropertyValue(`--${theme}-${part}`).trim();
        element.style.setProperty(`--${theme}-icon`, `linear-gradient(150deg,${shade("flap")},${shade("front")} 58%,${shade("shadow")})`);
      }
    }
    const path = iconPaths.get(entry.icon_id);
    if (path) {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 24 24");
      svg.append(path.cloneNode(true));
      element.append(svg);
    }
    return element;
  }

  function identity(entry, withSubtitle = true) {
    const row = node("div", "", "catalogue-action-identity");
    const text = node("div", "", "catalogue-identity");
    text.append(node("strong", entry.proposed_name));
    if (entry.name !== entry.proposed_name) text.append(node("span", `Было: ${entry.name}`, "catalogue-spending-type"));
    if (withSubtitle) {
      const subtitle = state.record === "source" ? "Источник дохода" : entry.parent_id
        ? `Подкатегория · ${entry.parent_name}` : entry.spending_type_label;
      if (subtitle) text.append(node("span", subtitle, "catalogue-spending-type"));
    }
    row.append(icon(entry), text);
    return row;
  }

  function target() {
    return state.entries.find(entry => entry.id === state.targetId);
  }

  function noun(entry) {
    return state.record === "source" ? "источник" : entry.parent_id ? "подкатегорию" : "категорию";
  }

  function childCount(count) {
    const last = count % 10, tens = count % 100;
    const word = tens >= 11 && tens <= 19 ? "подкатегорий" : last === 1 ? "подкатегория" : last >= 2 && last <= 4 ? "подкатегории" : "подкатегорий";
    return `${count} ${word}`;
  }

  function retainedNote() {
    if (!state.retained.length) return null;
    return node("p", `Ранее архивированные: ${state.retained.map(name => `«${name}»`).join(", ")}. Они останутся в архиве.`, "catalogue-action-note");
  }

  function renderConfirmation(data) {
    snapshot(data);
    state.token = data.confirmation;
    state.mode = "confirm";
    state.errors = {};
    const entry = target();
    const type = noun(entry);
    title.textContent = state.action === "archive" ? `Переместить ${type} в архив?`
      : `${state.action === "restore" ? "Восстановить" : "Удалить"} ${type}?`;
    content.replaceChildren(identity(entry));
    if (state.action === "delete") {
      const warning = node("div", "", "feedback-warning catalogue-action-warning");
      warning.append(node("strong", "Это действие необратимо."), node("p", `«${entry.name}» будет удалена навсегда. Восстановить её не получится.`));
      content.append(warning);
      return;
    }
    if (state.record === "source") {
      content.append(node("p", state.action === "archive" ? "Источник исчезнет из списка для новых доходов. История поступлений сохранится." : "Источник снова будет доступен для новых доходов. Цвет и иконка сохранятся."));
      return;
    }
    const children = state.entries.filter(item => item.id !== entry.id);
    if (children.length) {
      const message = state.action === "archive"
        ? `В архив уйдут категория и ${childCount(children.length)}. История сохранится.`
        : `Вместе с категорией восстановятся ${childCount(children.length)}, архивированные с ней.`;
      const list = node("div", "", "catalogue-action-children");
      for (const child of children) list.append(identity(child, false));
      content.append(node("p", message), list);
    } else if (state.action === "archive") {
      content.append(node("p", `«${entry.name}» исчезнет из активного списка. История сохранится.`));
      if (entry.parent_id) content.append(node("p", `«${entry.parent_name}» и остальные подкатегории останутся активными.`, "catalogue-action-note"));
    } else {
      const message = entry.parent_id ? `«${entry.proposed_name}» вернётся в список подкатегорий «${entry.parent_name}» с сохранённой иконкой.`
        : `«${entry.proposed_name}» снова будет доступна в списке категорий.`;
      content.append(node("p", message));
    }
    const note = retainedNote();
    if (note) content.append(note);
  }

  function snapshot(data) {
    state.entries = data.entries;
    state.targetId = String(data.target_id);
    state.retained = data.retained_names || [];
  }

  function keyFor(entry) {
    return state.record === "source" ? "name" : `names.${entry.id}`;
  }

  function messageFor(errors) {
    return (errors || []).map(error => error.message).join(" ");
  }

  function localNameError(value) {
    if (/[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/.test(value)) return "Введите название в одну строку.";
    const cleaned = value.replace(/[\t\x1f \u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]+/g, " ").replace(/^ +| +$/g, "");
    if (!cleaned) return "Введите название.";
    if ([...cleaned].length > 100) return "Не более 100 символов.";
    return "";
  }

  function conflictMessage(input) {
    return localNameError(input.value) || messageFor(state.errors[input.name]);
  }

  function updateConflictField(input) {
    const error = input.closest(".field").querySelector(".errorlist");
    const message = conflictMessage(input);
    error.textContent = message;
    error.hidden = !message;
    if (message) {
      input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", error.id);
    } else {
      input.removeAttribute("aria-invalid");
      input.removeAttribute("aria-describedby");
    }
  }

  function labelFor(entry) {
    if (state.record === "source") return "Новое название";
    return `${entry.parent_id ? "Подкатегория" : "Категория"} · ${entry.name}`;
  }

  function renderConflict(data) {
    if (data.entries) snapshot(data);
    state.mode = "conflict";
    state.token = null;
    state.errors = data.errors || {};
    const fields = state.entries.map(keyFor);
    for (const key of fields) if (state.errors[key]?.length) state.editable.add(key);
    title.textContent = state.record === "source" || state.editable.size === 1 ? "Укажи новое название" : "Укажи новые названия";
    content.replaceChildren();
    if (state.record === "source") content.append(identity(target()));
    content.append(node("p", state.record === "source" ? "Активный источник использует это название. Укажи другое." : "В активном списке уже есть эти названия. Укажи новые названия для восстановления."));
    for (const entry of state.entries) {
      const key = keyFor(entry);
      if (!state.editable.has(key)) {
        const row = node("div", "", "catalogue-action-conflict-static");
        row.append(node("span", entry.parent_id ? "Подкатегория" : "Категория"), node("strong", entry.proposed_name));
        content.append(row);
        continue;
      }
      const field = node("div", "", "field");
      const control = node("div", "", "control");
      const input = document.createElement("input");
      input.type = "text";
      input.name = key;
      input.id = `catalogue-action-name-${entry.id}`;
      input.defaultValue = entry.name;
      input.value = state.replacements.get(key) ?? entry.proposed_name;
      input.required = true;
      input.autocomplete = "off";
      const label = node("label", labelFor(entry));
      label.htmlFor = input.id;
      const error = node("p", "", "errorlist");
      error.id = `${input.id}-error`;
      control.append(input);
      field.append(label, control, error);
      content.append(field);
      updateConflictField(input);
      input.addEventListener("input", () => {
        state.replacements.set(key, input.value);
        delete state.errors[key];
        updateConflictField(input);
        syncButtons();
      });
    }
    const note = retainedNote();
    if (note) content.append(note);
    const unmatched = Object.entries(state.errors).filter(([key]) => !fields.includes(key));
    alert.textContent = unmatched.map(([, errors]) => messageFor(errors)).join(" ");
    alert.hidden = !alert.textContent;
  }

  function renderBlocked(message) {
    state.mode = "blocked";
    state.token = null;
    title.textContent = state.action === "delete" ? "Пока нельзя удалить" : state.action === "restore" ? "Пока нельзя восстановить" : "Пока нельзя архивировать";
    const warning = node("div", "", "catalogue-action-blocked");
    warning.append(symbol("settings-warning"), node("p", message));
    content.replaceChildren();
    if (target()) content.append(identity(target()));
    content.append(warning);
  }

  function renderRecovery(reason, message) {
    state.mode = "refresh";
    state.token = null;
    state.reason = reason;
    alert.textContent = message;
    alert.hidden = false;
    showCatalogueRecovery(reason, message, () => reload(), refresh);
  }

  function syncButtons() {
    submit.hidden = state.mode === "blocked" || state.mode === "refresh";
    submit.textContent = state.mode === "conflict" ? "Продолжить" : actions[state.action];
    submit.classList.toggle("btn-delete", state.action === "delete" && state.mode === "confirm");
    const conflictInputs = [...content.querySelectorAll("input")];
    submit.disabled = busy || (state.mode !== "confirm" && state.mode !== "conflict") || conflictInputs.some(input => conflictMessage(input));
    for (const input of conflictInputs) input.disabled = busy || state.mode === "refresh";
    cancel.hidden = state.mode === "blocked";
    cancel.disabled = busy;
    dismissButton.hidden = state.mode !== "blocked";
    dismissButton.disabled = busy;
    dismissButton.textContent = state.action === "restore" ? "Вернуться к архиву" : "Понятно";
    refresh.hidden = state.mode !== "refresh";
    refresh.disabled = busy;
    refresh.textContent = state.reason === "uncertain" ? "Проверить список" : "Обновить данные";
    form.querySelector(".modal-close").disabled = busy;
  }

  async function request(confirmed = false) {
    if (busy) return;
    const body = new FormData();
    body.set("csrfmiddlewaretoken", form.elements.csrfmiddlewaretoken.value);
    body.set("revision", state.revision);
    for (const [key, value] of state.replacements) body.set(key, value);
    if (confirmed) body.set("confirmation", state.token);
    busy = true;
    form.setAttribute("aria-busy", "true");
    alert.hidden = true;
    syncButtons();
    let saved = false;
    try {
      const response = await fetch(state.url, {
        method: "POST", body, headers: { "Accept": "application/json", "X-Requested-With": "XMLHttpRequest" },
        redirect: "error", signal: AbortSignal.timeout(15000),
      });
      if (response.status === 404) {
        renderRecovery("stale", "Запись больше недоступна. Обнови данные перед продолжением.");
      } else {
        const data = await response.json();
        if (response.status === 409) {
          renderRecovery("stale", data.error || "Данные бюджета изменились. Обнови данные перед подтверждением.");
        } else if (response.status === 422) {
          const errors = data.errors || {};
          const entries = data.entries || state.entries;
          if (state.action === "restore" && entries.some(entry => errors[keyFor(entry)]?.length)) {
            renderConflict(data);
          } else {
            renderBlocked(Object.values(errors).map(messageFor).join(" ") || "Не удалось выполнить действие.");
          }
        } else if (response.ok && confirmed && typeof data.message === "string") {
          saved = true;
          reload(true);
        } else if (response.ok && !confirmed && typeof data.confirmation === "string") {
          renderConfirmation(data);
        } else throw new Error("Unexpected catalogue action response");
      }
    } catch {
      renderRecovery("uncertain", "Не удалось узнать результат запроса. Введённые данные остались в форме. После восстановления связи проверь актуальный список.");
    } finally {
      if (!saved) {
        busy = false;
        form.removeAttribute("aria-busy");
        syncButtons();
        if (state.mode === "conflict") content.querySelector("[aria-invalid=true]")?.focus();
        else if (state.mode === "confirm") cancel.focus();
        else if (state.mode === "blocked") dismissButton.focus();
      }
    }
  }

  function open(trigger, editor) {
    const revision = editor ? editor.querySelector("[name=revision]").value : pageRevision;
    const data = { url: trigger.dataset.actionUrl, action: trigger.dataset.catalogueAction, record: trigger.dataset.actionRecord, revision };
    const editorForm = editor?.querySelector("[data-save]");
    const editorTrigger = editorForm && [...document.querySelectorAll(`[data-${data.record}-url]`)].find(button =>
      new URL(button.getAttribute(`data-${data.record}-url`), location.href).href === editorForm.action);
    function start() {
      state = { ...data, mode: "preview", token: null, targetId: "", entries: [], retained: [], errors: {}, editable: new Set(), replacements: new Map(), opener: trigger, editorTrigger };
      title.textContent = "Проверка данных";
      content.replaceChildren(node("p", "Загрузка…"));
      alert.hidden = true;
      form.elements.revision.value = revision;
      dialog.showModal();
      request();
    }
    if (editorForm && [...editorForm.querySelectorAll(fieldSelector)].some(isEdited)) {
      discard.returnValue = "";
      discard.addEventListener("close", () => {
        if (discard.returnValue !== "confirm") return;
        editor.close();
        start();
      }, { once: true });
      discard.showModal();
    } else start();
  }

  document.addEventListener("click", event => {
    const trigger = event.target.closest("[data-catalogue-action]");
    if (!trigger || trigger.disabled || dialog.open || !trigger.dataset.actionUrl) return;
    const editor = trigger.closest("dialog");
    if (editor?.querySelector("[aria-busy=true]")) return;
    open(trigger, editor);
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    if (submit.disabled || busy) return;
    if (state.mode === "conflict") {
      for (const input of content.querySelectorAll("input")) state.replacements.set(input.name, input.value);
      request(false);
    } else if (state.mode === "confirm" && state.token) request(true);
  });

  refresh.addEventListener("click", () => {
    if (busy) return;
    showCatalogueRecovery(state.reason, alert.textContent, () => reload(), refresh);
  });

  dialog.addEventListener("close", () => {
    if (!state) return;
    const opener = state.opener;
    if (opener.closest("dialog:not([open])")) {
      state.editorTrigger?.focus();
    } else opener.focus();
    state = null;
    content.replaceChildren();
    alert.hidden = true;
  });
})();
