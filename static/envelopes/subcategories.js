function subcategoryRow(child, tag) {
  const item = document.createElement(tag);
  item.className = "subcategory-row";
  const icon = document.createElement("span");
  icon.className = "subcategory-icon";
  icon.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24"><path/></svg>';
  icon.querySelector("path").setAttribute("d", child.icon_path);
  const label = document.createElement("span");
  label.textContent = child.name;
  item.append(icon, label);
  return item;
}

function updateChildCount(badge, count) {
  const words = {one: "категория", few: "категории", many: "категорий"};
  badge.hidden = !count;
  badge.textContent = count + " " + words[new Intl.PluralRules("ru").select(count)];
}

// Details save a single child immediately. Editor changes stay in the envelope draft.
function setupEnvelopeSubcategories(form) {
  const root = form.querySelector(".subcategories");
  const find = key => box.querySelector("[data-child-" + key + "]") ||
    root.querySelector("[data-child-" + key + "]");
  const list = root.querySelector(".subcategory-list");
  const box = root.querySelector(".subcategory-box");
  const title = root.querySelector(".subcategory-heading strong");
  const name = root.querySelector("#subcategory-name");
  const source = document.querySelector("#subcategory-picker-source");
  const picker = source.querySelector(".icon-picker");
  const icon = picker.querySelector("input");
  const trigger = picker.querySelector(".icon-trigger");
  const warning = box.querySelector("[role=alert]");
  const badge = form.querySelector("[data-subcategory-count]");
  const add = find("add");
  let rows = [];
  let archived = false;
  let current;
  let direct;
  const managing = () => form.closest("dialog").dataset.mode === "edit";

  function serialize() {
    return JSON.stringify(rows.map(({id, name, icon_id, archived}) => ({id, name, icon_id, archived})));
  }

  function notify() {
    add.value = serialize();
    add.dispatchEvent(new Event("input", {bubbles: true}));
  }

  function showList(focus) {
    source.append(picker);
    name.value = name.dataset.initialValue = "";
    current = null;
    box.hidden = true;
    const active = rows.filter(row => !row.archived).length;
    const count = rows.length - active;
    updateChildCount(badge, active);
    if (!count) archived = false;
    title.textContent = archived ? "В архиве · " + count : "Категории";
    add.hidden = archived || managing();
    find("empty").textContent = managing()
      ? "Добавить категорию можно в окне просмотра конверта."
      : "Можно добавить сейчас или позже. Категории используют общий остаток конверта.";
    find("back").hidden = !archived;
    find("archived").hidden = archived || !count;
    find("archived").textContent = "Архив · " + count;
    find("empty").hidden = Boolean(active || archived);
    list.hidden = !active && !archived;
    list.replaceChildren();
    for (const child of rows.filter(child => child.archived === archived)) {
      const row = subcategoryRow(child, "button");
      row.type = "button";
      const action = document.createElement("span");
      action.textContent = archived ? "Восстановить" : "›";
      if (!archived) action.setAttribute("aria-hidden", "true");
      row.append(action);
      row.addEventListener("click", () => {
        if (archived && !duplicate(child.name)) {
          child.archived = false;
          showList(child);
        } else {
          edit(child);
        }
      });
      list.append(row);
      if (child === focus) focus = row;
    }
    notify();
    if (focus) (focus instanceof HTMLElement ? focus : list.firstElementChild || (managing() ? form.elements.name : add)).focus();
  }

  function duplicate(value) {
    return rows.some(child => !child.archived && child !== current &&
      child.name.toLocaleLowerCase("ru") === value.toLocaleLowerCase("ru"));
  }

  function validate() {
    const value = name.value.trim().replace(/\s+/g, " ");
    warning.hidden = !duplicate(value);
    warning.textContent = warning.hidden ? "" : "Такая категория уже есть. Введи другое название.";
    find("apply").disabled = !value || !icon.value || !warning.hidden;
    return value;
  }

  function edit(child) {
    current = child;
    title.textContent = child ? "Изменить категорию" : "Новая категория";
    list.hidden = add.hidden = find("archived").hidden = find("back").hidden = find("empty").hidden = true;
    box.hidden = false;
    name.value = name.dataset.initialValue = child?.name || "";
    find("picker").append(picker);
    icon.value = trigger.dataset.initialValue = child?.icon_id || "";
    icon.dispatchEvent(new Event("change"));
    find("delete").hidden = !child || child.used;
    find("archive").hidden = !child?.used || archived;
    find("apply").textContent = archived ? "Восстановить" : child ? "Готово" : "Добавить";
    find("hint").textContent = !child ? "Цвет и тип — как у конверта." : child.used
      ? "Есть расходы. В архиве история сохранится." : "Расходов пока нет. Можно удалить.";
    if (!direct) notify();
    validate();
    name.focus();
    box.scrollIntoView({block: "nearest"});
  }

  function closeDirect() {
    if (!direct) return;
    const {button} = direct;
    direct = null;
    box.hidden = true;
    source.append(picker);
    root.insertBefore(box, find("archived"));
    name.value = name.dataset.initialValue = "";
    button.hidden = false;
    button.setAttribute("aria-expanded", "false");
    if (button.closest("dialog").open) button.focus({preventScroll: true});
  }

  add.addEventListener("click", () => edit(null));
  find("archived").addEventListener("click", () => { archived = true; showList(true); });
  find("back").addEventListener("click", () => { archived = false; showList(add); });
  find("cancel").addEventListener("click", () => direct ? closeDirect() : showList(current || add));
  find("delete").addEventListener("click", () => {
    rows = rows.filter(child => child !== current);
    showList(true);
  });
  find("archive").addEventListener("click", () => {
    current.archived = true;
    showList(true);
  });
  name.addEventListener("input", validate);
  icon.addEventListener("change", validate);
  name.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) {
      event.preventDefault();
      find("apply").click();
    }
  });
  find("apply").addEventListener("click", async () => {
    if (direct) {
      const session = direct;
      const value = validate();
      if (find("apply").disabled || box.inert) return;
      box.inert = true;
      try {
        await session.save(value, icon.value);
        if (direct === session) closeDirect();
      } catch (error) {
        if (direct === session) {
          warning.textContent = error.message;
          warning.hidden = false;
        }
      } finally {
        box.inert = false;
      }
      return;
    }
    const child = current || {};
    Object.assign(child, {
      name: validate(), icon_id: icon.value, archived: false,
      icon_path: trigger.querySelector("path").getAttribute("d"),
    });
    if (!current) rows.push(child);
    archived = false;
    showList(child);
  });
  return {
    closeDirect,
    openDirect(button, items, save) {
      direct = {button, save};
      rows = items;
      archived = false;
      button.setAttribute("aria-expanded", "true");
      button.hidden = true;
      button.parentElement.after(box);
      edit(null);
    },
    load(items) {
      rows = items.map(item => ({...item}));
      archived = false;
      showList();
      add.dataset.initialValue = add.value;
    },
    serialize,
    editing: () => !box.hidden,
    setColor: colors => { root.style.cssText = colors; },
  };
}
