function setupEnvelopePicker(form) {
  const trigger = form.querySelector("#category-envelope");
  const hint = form.querySelector("#category-envelope-hint");
  const field = form.elements.namedItem("envelope_choice");
  const picker = document.getElementById("category-envelope-picker");
  const options = picker.querySelector("[data-options]");
  const search = picker.querySelector("input[type=search]");
  const submit = picker.querySelector("button[type=submit]");
  const confirmation = document.getElementById("category-envelope-confirm");
  const template = document.getElementById("category-envelope-icon");
  let draft, cards, child, parent, choices;
  let iconIndex = 0;

  function prepare(data) {
    draft = data;
    cards = new Map(data.envelope_groups.flatMap(group => group.cards.map(card => [card.id, card])));
    choices = new Map();
  }

  function icon(card) {
    const node = template.content.firstElementChild.cloneNode(true);
    for (const theme of ["light", "dark"]) {
      for (const part of ["flap", "front", "shadow"]) {
        node.style.setProperty(`--${theme}-${part}`, card.color[theme][part]);
      }
    }
    // Each copy needs its own gradient references, including the comparison cards.
    const key = ++iconIndex;
    for (const gradient of node.querySelectorAll("[id]")) {
      const fill = node.querySelector(`[fill="url(#${gradient.id})"]`);
      gradient.id += "-" + key;
      fill.setAttribute("fill", `url(#${gradient.id})`);
    }
    for (const path of node.querySelectorAll(".envelope-glyph path")) path.setAttribute("d", card.icon);
    return node;
  }

  function display(node, id) {
    const card = cards.get(id);
    if (card) node.replaceChildren(icon(card), card.name);
    else node.textContent = "Без конверта";
  }

  function subject(name) {
    const label = child ? "Подкатегория" : "Категория";
    return name.trim() ? `${label} «${name.trim()}»` : label;
  }

  function show(isChild, parentInfo) {
    child = isChild;
    parent = child ? parentInfo : null;
    const initial = draft.category?.envelope_choice ?? (child ? "inherit" : "");
    trigger.dataset.initialValue = initial;
    const key = child ? parent?.id : "root";
    trigger.value = field.value = choices.get(key) ?? initial;
    form.querySelector("[data-inheritance-count]").textContent = !child && draft.child_count
      ? `· Наследуют ${draft.inherited_count} из ${draft.child_count}` : "";
    const inherited = field.value === "inherit";
    const parentCard = cards.get(parent?.envelope_id);
    display(trigger.querySelector("[data-selection]"), inherited ? parent?.envelope_id : field.value);
    if (child) {
      if (!parent) hint.textContent = "Сначала выберите родительскую категорию.";
      else if (inherited) hint.textContent = `Наследуется от категории «${parent.name}».`;
      else if (parentCard) hint.textContent = `У категории «${parent.name}» выбран конверт «${parentCard.name}».`;
      else hint.textContent = "Отдельный выбор для подкатегории.";
    } else {
      hint.textContent = "Новые подкатегории наследуют цвет, тип расходов и конверт.";
    }
    trigger.disabled = child && !parent;
  }

  function option(value, card, title, description = "") {
    const label = document.createElement("label");
    label.className = "choice";
    if (card) {
      label.append(icon(card));
    } else {
      const symbol = document.createElement("span");
      symbol.className = "choice-symbol";
      symbol.setAttribute("aria-hidden", "true");
      symbol.textContent = value === "inherit" ? "↳" : "×";
      label.append(symbol);
    }
    const text = document.createElement("span");
    text.textContent = title;
    const initial = trigger.dataset.initialValue;
    if (draft.category && value === initial) description = ["Сейчас", description].filter(Boolean).join(" · ");
    if (description) {
      const small = document.createElement("small");
      small.textContent = description;
      text.append(small);
    }
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = "envelope";
    radio.value = value;
    radio.checked = value === field.value;
    label.append(text, radio);
    return label;
  }

  function filter() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    let matches = 0;
    for (const label of options.querySelectorAll("label")) {
      label.hidden = !label.textContent.toLocaleLowerCase("ru").includes(query);
      if (!label.hidden) matches++;
    }
    for (const section of options.querySelectorAll("section")) {
      section.hidden = !section.querySelector("label:not([hidden])");
    }
    const status = picker.querySelector("[role=status]");
    status.textContent = !matches ? "Ничего не найдено" : !cards.size ? "Нет активных конвертов" : "";
    status.hidden = !status.textContent;
    submit.disabled = !options.querySelector("label:not([hidden]) input:checked");
  }

  trigger.addEventListener("click", () => {
    search.value = "";
    picker.querySelector("[data-subject]").textContent = subject(form.elements.namedItem("name").value);
    options.replaceChildren(option("", null, "Без конверта"));
    const parentId = parent?.envelope_id;
    const likeParent = parent ? `Как у категории «${parent.name}»` : "";
    if (child && !parentId) options.append(option("inherit", null, likeParent, "Пока без конверта"));
    for (const group of draft.envelope_groups) {
      const section = document.createElement("section");
      const heading = document.createElement("h3");
      heading.textContent = group.name;
      section.append(heading);
      for (const card of group.cards) {
        if (card.id === parentId) {
          section.append(option("inherit", card, card.name, likeParent));
          // Preserve an independent override that now happens to match the parent.
          if (trigger.dataset.initialValue !== card.id) continue;
          section.append(option(card.id, card, card.name, "Отдельная привязка"));
        } else section.append(option(card.id, card, card.name));
      }
      options.append(section);
    }
    filter();
    picker.showModal();
    picker.querySelector(".modal-body").scrollTop = 0;
  });

  search.addEventListener("input", filter);
  options.addEventListener("change", filter);
  picker.addEventListener("submit", event => {
    event.preventDefault();
    if (submit.disabled) return;
    choices.set(child ? parent.id : "root", options.querySelector("input:checked").value);
    show(child, parent);
    field.dispatchEvent(new Event("change", { bubbles: true }));
    picker.close();
  });

  function confirm(preview, save) {
    confirmation.querySelector("[data-subject]").textContent = subject(preview.name);
    display(confirmation.querySelector("[data-old]"), preview.old_id);
    display(confirmation.querySelector("[data-new]"), preview.new_id);
    function summary(selector, title, names) {
      const section = confirmation.querySelector(selector);
      section.hidden = !names.length;
      const label = document.createElement("strong");
      label.textContent = title;
      section.replaceChildren(label, names.join(", "));
    }
    summary("[data-change]", "Перейдут вместе с категорией", preview.inherited);
    summary("[data-retained]", "Останутся без изменений", preview.retained.map(item => {
      const card = cards.get(item.envelope_id);
      return item.name + " — " + (card ? `«${card.name}»` : "без конверта");
    }));
    if (child || !preview.inherited.length) {
      const message = confirmation.querySelector("[data-change]");
      message.hidden = false;
      const target = cards.get(preview.new_id);
      message.textContent = target
        ? `Для новых расходов будет выбран конверт «${target.name}».`
        : "Для новых расходов конверт не будет выбран автоматически.";
    }
    confirmation.onsubmit = event => {
      event.preventDefault();
      confirmation.close();
      save(preview.confirmation);
    };
    confirmation.showModal();
  }
  return { prepare, show, confirm };
}
