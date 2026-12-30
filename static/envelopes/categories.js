(() => {
  const trigger = document.querySelector("#envelope-categories");
  const form = trigger.form;
  const dialog = document.querySelector("#envelope-category-picker");
  const search = dialog.querySelector("[type=search]");
  const list = dialog.querySelector(".link-list");
  const choices = [...list.querySelectorAll("input")];
  const groups = [...list.querySelectorAll("section")].map(section => ({
    section,
    toggle: section.querySelector("button"),
    root: section.querySelector("input"),
    children: [...section.querySelectorAll(".link-child input")],
    count: section.querySelector("small"),
  }));
  const assignment = box => box.parentElement.querySelector("[data-envelope]");
  const selectedIds = set => choices.filter(box => set.has(box.value)).map(box => box.value);
  let selected, whole;

  function apply() {
    // The trigger participates in the shared discard check. Keep its value independent
    // of click order and send the two arrays only when the draft was changed.
    trigger.value = JSON.stringify([selectedIds(selected), selectedIds(whole)]);
    trigger.querySelector("span").textContent = selected.size ? "Выбрано: " + selected.size : "Выбрать";
  }

  form.addEventListener("envelope-draft", ({detail}) => {
    selected = new Set();
    whole = new Set();
    for (const box of choices) {
      const current = assignment(box);
      if (!current) continue;
      current.hidden = detail === current.dataset.envelope;
      if (current.hidden) {
        selected.add(box.value);
        box.removeAttribute("aria-describedby");
      } else {
        box.setAttribute("aria-describedby", current.id);
      }
    }
    apply();
    trigger.dataset.initialValue = trigger.value;
  });
  form.addEventListener("formdata", ({formData}) => {
    if (trigger.value === trigger.dataset.initialValue) return;
    const [ids, branches] = JSON.parse(trigger.value);
    formData.set("category_ids", JSON.stringify(ids));
    formData.set("whole_ids", JSON.stringify(branches));
  });

  function filter() {
    const query = search.value.trim().toLocaleLowerCase("ru");
    const matches = box => box.getAttribute("aria-label").toLocaleLowerCase("ru").includes(query);
    for (const group of groups) {
      const {section, root, children, toggle} = group;
      const match = matches(root);
      section.hidden = !match && !children.some(matches);
      if (!toggle) continue;
      const expanded = query ? !group.collapsedMatch : group.open;
      toggle.setAttribute("aria-expanded", String(expanded));
      document.getElementById(toggle.getAttribute("aria-controls")).hidden = !expanded;
      for (const box of children) box.closest(".link-child").hidden = !match && !matches(box);
    }
    list.querySelector("[data-empty]").hidden = groups.some(group => !group.section.hidden);
  }

  function update() {
    let parents = 0;
    for (const {root, children, count} of groups) {
      const linked = selected.has(root.value);
      if (linked) parents++;
      const total = children.filter(box => selected.has(box.value)).length;
      root.checked = linked && total === children.length;
      root.indeterminate = !root.checked && (linked || total > 0);
      if (count) count.textContent = total + " из " + children.length;
      for (const box of children) box.checked = selected.has(box.value);
    }
    const conflict = choices.some(box => {
      const current = assignment(box);
      return selected.has(box.value) && current && !current.hidden;
    });
    dialog.querySelector("output").textContent =
      "Категорий: " + parents + " · Подкатегорий: " + (selected.size - parents);
    dialog.querySelector(".link-hint span").textContent = conflict
      ? "Часть категорий уже связана с другим конвертом. Подтверди смену при сохранении."
      : parents ? "Новые подкатегории выбранных категорий попадут в этот конверт автоматически."
        : "Выбери категорию целиком, чтобы новые подкатегории тоже попадали в конверт.";
  }

  for (const group of groups) {
    const {toggle, root, children} = group;
    toggle?.addEventListener("click", () => {
      if (search.value.trim()) group.collapsedMatch = !group.collapsedMatch;
      else group.open = !group.open;
      filter();
    });
    root.addEventListener("change", () => {
      // Selecting a branch includes children hidden by search.
      for (const box of [root, ...children]) {
        if (root.checked) selected.add(box.value);
        else selected.delete(box.value);
      }
      // Only a matching direct override needs an explicit instruction to start
      // inheriting. Otherwise clearing and reselecting a branch is a no-op.
      const overrides = children.some(box => box.hasAttribute("data-explicit") && assignment(box).hidden);
      if (root.checked && overrides) whole.add(root.value);
      else whole.delete(root.value);
      group.open = true;
      group.collapsedMatch = false;
      filter();
      update();
    });
    for (const box of children) {
      box.addEventListener("change", () => {
        if (box.checked) selected.add(box.value);
        else selected.delete(box.value);
        if (!children.some(item => selected.has(item.value))) {
          selected.delete(root.value);
          whole.delete(root.value);
        }
        update();
      });
    }
  }
  search.addEventListener("input", () => {
    for (const group of groups) group.collapsedMatch = false;
    filter();
    list.scrollTop = 0;
  });
  trigger.addEventListener("click", () => {
    const [ids, branches] = JSON.parse(trigger.value);
    selected = new Set(ids);
    whole = new Set(branches);
    const name = form.elements.namedItem("name").value.trim();
    dialog.querySelector("h2 small").textContent = name ? "Конверт «" + name + "»" : "Новый конверт";
    search.value = "";
    const first = groups.find(group => group.children.some(box => selected.has(box.value))) ||
      groups.find(group => group.children.length);
    for (const group of groups) group.open = group === first;
    filter();
    update();
    dialog.showModal();
    list.scrollTop = dialog.querySelector("form").scrollTop = 0;
    if (!search.disabled) search.focus({preventScroll: true});
  });
  dialog.addEventListener("submit", event => {
    event.preventDefault();
    apply();
    dialog.close();
    trigger.dispatchEvent(new Event("input", {bubbles: true}));
  });
})();
