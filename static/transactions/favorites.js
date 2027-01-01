(() => {
  const panel = document.querySelector("[data-home-favorites]");
  const dialog = document.querySelector("[data-favorite-picker]");
  const query = dialog.querySelector("input");
  const warning = dialog.querySelector("[role=alert]");
  const create = dialog.querySelector("[data-create-envelope]");
  const gear = panel.querySelector("[data-manage-favorites]");
  const slots = [...panel.querySelectorAll("[data-slot]")];
  const cards = new Map([...panel.querySelectorAll("[data-envelope-card]")].map(card => [
    card.dataset.envelopeCard, card,
  ]));
  const rows = new Map([...dialog.querySelectorAll("[data-favorite-row]")].map(row => [
    row.dataset.favoriteRow, row,
  ]));
  let target;
  let lastOpened;
  let pending = false;
  const blocked = () => pending || panel.getAttribute("aria-busy") === "true";
  const pinned = card => card.dataset.favorite === "true";
  const count = () => [...cards.values()].filter(pinned).length;

  // Choose legible text independently of the page theme, preserving the saved paper.
  function setContrast(slot) {
    if (!slot.dataset.slotId) return;
    const icon = slot.querySelector(".envelope-icon");
    for (const theme of ["light", "dark"]) {
      const hex = icon.style.getPropertyValue("--" + theme + "-front").trim();
      slot.style.setProperty("--" + theme + "-tone", hex);
      const [r, g, b] = hex.slice(1).match(/../g).map(pair => {
        const c = parseInt(pair, 16) / 255;
        return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
      });
      const luminance = .2126 * r + .7152 * g + .0722 * b;
      slot.style.setProperty("--" + theme + "-ink", luminance >= .28 ? "#10283f" : luminance > .179 ? "#000" : "#fff");
    }
  }

  for (const slot of slots) {
    setContrast(slot);
    const card = cards.get(slot.dataset.slotId);
    if (card) card.dataset.favoriteSlot = slot.dataset.slot;
  }

  function filter() {
    const name = query.value.trim().toLocaleLowerCase("ru");
    let matches = 0;
    for (const [id, row] of rows) {
      const selected = pinned(cards.get(id));
      const text = row.querySelector("[data-option-name]").textContent.toLocaleLowerCase("ru");
      row.hidden = (target && selected) || !text.includes(name);
      if (!row.hidden) matches++;
      if (target) row.removeAttribute("aria-pressed");
      else row.setAttribute("aria-pressed", String(selected));
      row.querySelector("b").hidden = !target;
      row.querySelector(".envelope-star").hidden = Boolean(target);
    }
    dialog.querySelector("[data-no-favorites]").hidden = matches > 0;
    dialog.querySelector("[data-favorite-count]").textContent =
      (target ? "Место " + target.dataset.slot : "Выбрано " + count()) + " из " + slots.length;
  }

  function pick(slot) {
    if (blocked()) return;
    target = slot;
    dialog.querySelector("h2").textContent = slot ? "Выбрать конверт" : "Избранные конверты";
    dialog.querySelector(".modal-footer").hidden = !slot;
    create.dataset.favoriteSlot = slot?.dataset.slot || "";
    warning.hidden = true;
    query.value = "";
    filter();
    dialog.showModal();
    dialog.querySelector(".modal-body").scrollTop = 0;
  }

  function warn(message) {
    warning.textContent = message;
    warning.hidden = false;
    warning.scrollIntoView({block: "nearest"});
  }

  function toggle(card, slot) {
    if (blocked()) return;
    warning.hidden = true;
    if (!pinned(card) && count() >= slots.length) return warn(panel.dataset.favoriteWarning);
    if (slot) card.dataset.targetSlot = slot.dataset.slot;
    card.querySelector(".envelope-star").click();
    delete card.dataset.targetSlot;
  }

  function paint(slot, id) {
    if (slot.dataset.slotId === id) return;
    const row = rows.get(id);
    const open = slot.querySelector("[data-slot-open]");
    const star = slot.querySelector("[data-slot-star]");
    const name = row?.querySelector("[data-option-name]").textContent || "";
    slot.dataset.slotId = id;
    open.querySelector(".favorite-plus").hidden = Boolean(row);
    const icon = open.querySelector(".envelope-icon");
    const source = row?.querySelector(".envelope-icon");
    icon.style.cssText = source?.style.cssText || "";
    for (const path of icon.querySelectorAll(".envelope-glyph path")) {
      path.setAttribute("d", source?.querySelector(".envelope-glyph path").getAttribute("d") || "");
    }
    setContrast(slot);
    const label = open.querySelector("b");
    label.hidden = !row;
    label.textContent = label.title = name;
    const amount = open.querySelector("strong");
    amount.hidden = !row;
    amount.textContent = row?.querySelector("strong").textContent || "";
    amount.classList.toggle("favorite-deficit", Boolean(row?.querySelector(".favorite-deficit")));
    open.setAttribute("aria-label", row ? "Открыть конверт «" + name + "»" : "Добавить на место " + slot.dataset.slot);
    star.hidden = !row;
    star.setAttribute("aria-label", "Убрать из избранного " + name);
  }

  for (const slot of slots) {
    slot.querySelector("[data-slot-open]").addEventListener("click", () => {
      if (blocked()) return;
      const card = cards.get(slot.dataset.slotId);
      if (!card) return pick(slot);
      lastOpened = slot;
      card.querySelector("[data-open-envelope]").click();
    });
    slot.querySelector("[data-slot-star]").addEventListener("click", () => toggle(cards.get(slot.dataset.slotId)));
  }
  gear.addEventListener("click", () => pick(null));
  query.addEventListener("input", filter);
  dialog.querySelector("form").addEventListener("submit", event => event.preventDefault());
  dialog.querySelector(".modal-close").addEventListener("click", () => dialog.close());
  for (const [id, row] of rows) {
    row.addEventListener("click", () => toggle(cards.get(id), target));
  }
  create.addEventListener("click", () => dialog.close(), true);
  dialog.addEventListener("cancel", event => {
    if (pending) event.preventDefault();
  });
  document.querySelector("#envelope-details").addEventListener("close", () => {
    if (!document.querySelector("dialog[open]")) lastOpened?.querySelector("[data-slot-open]").focus();
  });

  function busy(value) {
    pending = value;
    dialog.querySelector(".modal-close").disabled = create.disabled = value;
    dialog.querySelector("form").setAttribute("aria-busy", String(value));
  }
  panel.addEventListener("favorite-started", () => busy(true));
  panel.addEventListener("favorite-finished", () => busy(false));
  panel.addEventListener("favorite-failed", event => {
    if (dialog.open) warn(event.detail);
  });
  panel.addEventListener("favorite-changed", () => {
    const active = document.activeElement;
    const occupied = new Map();
    for (const [id, card] of cards) {
      if (pinned(card)) occupied.set(card.dataset.favoriteSlot, id);
    }
    for (const slot of slots) paint(slot, occupied.get(slot.dataset.slot) || "");
    if (dialog.open && target) {
      dialog.close();
      target.querySelector("[data-slot-open]").focus();
    } else if (dialog.open) {
      filter();
    } else if (active.matches("[data-slot-star]")) {
      active.closest("[data-slot]").querySelector("[data-slot-open]").focus();
    }
  });
})();
