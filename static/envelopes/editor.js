(() => {
  const overview = document.querySelector("[data-envelope-overview]");
  const editor = document.querySelector("#envelope-editor");
  const details = document.querySelector("#envelope-details");
  const changeType = document.querySelector("#envelope-change-type");
  const notice = document.querySelector("#envelope-notice");
  const success = document.querySelector(".toast:not(#envelope-notice)");
  const form = editor.querySelector("form");
  const field = name => form.elements.namedItem(name);
  const title = field("name");
  const type = field("envelope_type");
  const favorite = field("is_favorite");
  const submit = form.querySelector("[type=submit]");
  const preview = form.querySelector(".envelope-card");
  const cards = [...overview.querySelectorAll("[data-envelope-card]")];
  const typeNames = new Map([...type.options].map(option => [option.value, option.textContent]));
  let timer;
  let current;
  let editing;
  let pending = false;

  function hideNotice() {
    clearTimeout(timer);
    notice.hidden = true;
    success.hidden = true;
  }

  function warn(message) {
    hideNotice();
    // A native modal makes everything outside it inert, including the dismiss button.
    const host = editor.open ? editor : details.open ? details : document.body;
    host.append(notice);
    const split = message.indexOf(". ") + 1;
    notice.querySelector("strong").textContent = split ? message.slice(0, split) : message;
    notice.querySelector("span").textContent = split ? message.slice(split).trim() : "";
    notice.hidden = false;
    timer = setTimeout(hideNotice, 3000);
  }
  notice.querySelector("button").addEventListener("click", hideNotice);
  for (const dialog of [details, editor]) dialog.addEventListener("close", hideNotice);

  const {
    request, errorMessage, rub, copyIcon, progress, showDetails, loadHistory, openLifecycle,
  } = setupEnvelopeDetails(details, overview);
  const bills = setupEnvelopeBills({overview, details, editor, request, errorMessage, rub});
  const move = setupReallocation(overview, cards, openLifecycle);
  const moveCurrent = details.querySelector("[data-reallocate]");
  const moveAny = document.querySelector(".envelope-summary [data-reallocate]");
  moveAny.disabled = !cards.some(card => Number(card.dataset.balance) > 0);
  moveAny.addEventListener("click", () => { if (!pending) move(); });
  moveCurrent.addEventListener("click", () => { if (!pending) move(current); });
  const fund = form.querySelector("[data-fund]");
  const topUp = details.querySelector("[data-top-up]");
  function distribute(id) {
    window.location.assign(overview.dataset.fundUrl + "?envelope=" + id);
  }
  topUp.disabled = !overview.dataset.fundUrl;
  topUp.addEventListener("click", () => distribute(current.envelope.id));
  function syncFund() {
    fund.disabled = !overview.dataset.fundUrl || submit.disabled;
  }
  new MutationObserver(syncFund).observe(submit, {attributes: true, attributeFilter: ["disabled"]});
  fund.addEventListener("click", () => save(null, true));

  function atLimit(card) {
    return card?.dataset.favorite !== "true" &&
      cards.filter(item => item.dataset.favorite === "true").length >= Number(overview.dataset.favoriteLimit);
  }

  async function star(card) {
    if (pending) return;
    if (atLimit(card)) return warn(overview.dataset.favoriteWarning);
    hideNotice();
    pending = true;
    const body = new FormData();
    body.set("csrfmiddlewaretoken", field("csrfmiddlewaretoken").value);
    body.set("revision", overview.dataset.revision);
    body.set("is_favorite", String(card.dataset.favorite !== "true"));
    try {
      const url = card.querySelector("[data-open-envelope]").dataset.favoriteUrl;
      const {revision, envelope} = await request(url, body);
      overview.dataset.revision = revision;
      card.dataset.favorite = String(envelope.is_favorite);
      card.querySelector(".envelope-star").setAttribute("aria-pressed", card.dataset.favorite);
      if (details.open) {
        current.envelope = envelope;
        details.querySelector(".envelope-star").setAttribute("aria-pressed", card.dataset.favorite);
      }
      overview.dispatchEvent(new Event("favorite-changed"));
      if (!details.open && !card.getClientRects().length) focusSearch();
    } catch (error) {
      warn(errorMessage(error));
    } finally {
      pending = false;
    }
  }

  function focusSearch() {
    overview.querySelector("[data-search]").focus();
  }

  details.querySelector(".envelope-star").addEventListener("click", () => star(current.card));
  details.addEventListener("close", () => {
    if (!current.card.getClientRects().length) focusSearch();
  });
  for (const card of cards) {
    const open = card.querySelector("[data-open-envelope]");
    card.querySelector(".envelope-star").addEventListener("click", () => star(card));
    open.addEventListener("click", async () => {
      if (pending) return;
      hideNotice();
      pending = true;
      try {
        const {revision, envelope} = await request(open.dataset.details);
        if (String(revision) !== overview.dataset.revision) {
          return warn("Бюджет изменился. Обнови страницу.");
        }
        current = {card, envelope};
        moveCurrent.disabled = Number(envelope.balance) <= 0;
        showDetails(card, envelope);
        bills.show(envelope);
      } catch (error) {
        warn(errorMessage(error));
      } finally {
        pending = false;
      }
    });
  }

  const alert = form.querySelector("[role=alert]");
  const children = setupEnvelopeSubcategories(form);
  const addChild = details.querySelector("[data-child-add]");
  details.addEventListener("close", children.closeDirect);
  addChild.addEventListener("click", () => {
    if (pending) return;
    const record = current;
    children.openDirect(addChild, record.envelope.subcategories, async (name, iconId) => {
      if (pending) throw new Error("Дождитесь завершения операции.");
      pending = true;
      const body = new FormData();
      body.set("csrfmiddlewaretoken", field("csrfmiddlewaretoken").value);
      body.set("revision", overview.dataset.revision);
      body.set("name", name);
      body.set("icon_id", iconId);
      try {
        const url = record.card.querySelector("[data-open-envelope]").dataset.addChildUrl;
        const {revision, envelope} = await request(url, body);
        overview.dataset.revision = revision;
        record.envelope = envelope;
        const badge = record.card.querySelector("[data-subcategory-count]");
        const count = envelope.subcategories.filter(item => !item.archived).length;
        updateChildCount(badge, count);
        if (details.open && current === record) loadHistory(envelope, true);
      } catch (error) {
        throw new Error(errorMessage(error));
      } finally {
        pending = false;
      }
    });
  });
  const {fill, syncForm, setErrors, cleanName} = setupEnvelopeAppearance(editor, (key, normalize) =>
    cards.some(card => card !== editing?.card && normalize(card.querySelector("h3").textContent) === key),
    children);

  function openEditor(record, group = "") {
    if (pending) return;
    hideNotice();
    children.closeDirect();
    editing = record;
    const previous = record?.envelope;
    form.reset();
    editor.dataset.mode = previous ? "edit" : "create";
    form.querySelector("h2").textContent = previous ? "Редактировать конверт" : "Создать конверт";
    submit.textContent = previous ? "Сохранить изменения" : "Создать";
    form.querySelector("[data-fund]").hidden = Boolean(previous);
    form.querySelector("[data-manage]").hidden = !previous;
    form.querySelector("[data-delete]").hidden = !previous?.can_delete;
    const restriction = form.querySelector("[data-delete-hint]");
    restriction.hidden = !previous || previous.can_delete;
    restriction.textContent = previous?.delete_hint || "Нельзя удалить конверт с историей.";
    const balance = rub(previous?.balance ?? 0);
    preview.querySelector(".envelope-amount").textContent = balance;
    preview.querySelector(".envelope-amount").style.setProperty("--digits", balance.length);
    preview.querySelector("p").textContent = "Потрачено " + rub(previous?.spent ?? 0);
    fill(previous, group);
    bills.begin(previous);
    syncFund();
  }

  for (const button of document.querySelectorAll("[data-create-envelope]")) {
    button.addEventListener("click", () => openEditor(null, button.dataset.createEnvelope));
  }
  details.querySelector("[data-archive]").addEventListener("click", () => {
    if (!pending) move(current, true);
  });
  for (const action of ["archive", "delete"]) {
    form.querySelector("[data-" + action + "]").addEventListener("click", () => {
      if (pending || !editing) return;
      const dirty = [...form.querySelectorAll(fieldSelector)].some(isEdited);
      if (action === "archive") return move(editing, true, dirty);
      openLifecycle(action, editing.envelope.lifecycle_url, editing.card, dirty);
    });
  }
  details.querySelector("[data-edit]").addEventListener("click", () => openEditor(current));
  form.addEventListener("input", event => {
    if (event.target === favorite) {
      if (favorite.checked && atLimit(editing?.card)) {
        favorite.checked = false;
        warn(overview.dataset.favoriteWarning);
      }
    }
    if (event.target.name || event.target.dataset.fieldName) syncForm();
  });
  function showChange(result) {
    const find = selector => changeType.querySelector(selector);
    copyIcon(preview, changeType);
    find("[data-name]").textContent = cleanName(title.value);
    find("[data-before]").textContent = typeNames.get(result.previous_type);
    find("[data-after]").textContent = typeNames.get(result.proposed_type);
    find("[data-balance]").textContent = rub(result.balance);
    find("[data-target]").hidden = !result.target_amount;
    if (result.target_amount) find("[data-target] strong").textContent = rub(result.target_amount);
    progress(changeType, result.progress);
    find("[data-impact]").textContent = result.target_amount
      ? "Деньги останутся в конверте и пойдут в зачёт цели. История операций сохранится."
      : editing.envelope.target_amount
        ? "Цель перестанет действовать. Остаток и история операций сохранятся."
        : "Деньги останутся в конверте. История операций сохранится.";
    changeType.showModal();
  }

  let confirmation;
  async function save(token, distributeAfter = false) {
    if (pending || submit.disabled) return;
    if (!bills.ready()) return;
    const urls = editing?.card.querySelector("[data-open-envelope]").dataset;
    const compare = editing && type.value !== editing.envelope.envelope_type && !token;
    const body = new FormData(form);
    body.set("revision", overview.dataset.revision);
    if (token) body.set("confirmation", token);
    body.set("subcategories", children.serialize());
    if (bills.changes().length) body.set("bill_links", JSON.stringify(bills.changes()));
    hideNotice();
    pending = true;
    form.setAttribute("aria-busy", "true");
    const enabled = form.querySelectorAll("button:enabled, input:enabled, textarea:enabled, select:enabled");
    for (const control of enabled) control.disabled = true;
    let result;
    try {
      result = await request(compare ? urls.previewUrl : urls?.editUrl || form.action, body);
    } catch (error) {
      const invalid = setErrors(error.fields || {});
      if (invalid) {
        invalid.focus();
        invalid.scrollIntoView({block: "nearest"});
      } else {
        alert.textContent = errorMessage(error);
        alert.hidden = false;
        alert.scrollIntoView({block: "nearest"});
      }
    } finally {
      for (const control of enabled) control.disabled = false;
      form.removeAttribute("aria-busy");
      pending = false;
    }
    if (!result) {
      submit.disabled = Boolean(form.querySelector("[aria-invalid=true]"));
      form.querySelector("[aria-invalid=true]")?.focus({preventScroll: true});

    } else if (compare) {
      confirmation = result.token;
      showChange(result);
    } else {
      submit.disabled = true;
      if (distributeAfter) distribute(result.envelope.id);
      else window.location.reload();
    }
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    save();
  });
  changeType.querySelector("[data-confirm-type]").addEventListener("click", () => {
    changeType.close();
    save(confirmation);
  });
})();
