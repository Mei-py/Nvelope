(() => {
  const dialog = document.getElementById("category-dialog");
  if (!dialog?.showModal) return;
  const form = dialog.querySelector("form");
  const name = form.elements.namedItem("name");
  const kind = form.elements.namedItem("kind");
  const parent = form.elements.namedItem("parent_id");
  const spending = form.elements.namedItem("spending_type");
  const envelopes = setupEnvelopePicker(form);
  const colors = [...form.querySelectorAll("input[name=color_id]")];
  const preview = form.querySelector("[data-category-preview]");
  const inheritedSwatch = form.querySelector("[data-inherited-swatch]");
  const title = dialog.querySelector("h2");
  const modes = [...form.querySelectorAll("[data-kind]")];
  const switcher = form.querySelector("[data-create-mode]");
  const fields = switcher.parentElement;
  const header = form.querySelector(".modal-header");
  const wide = matchMedia("(width > 760px) and (height > 360px)");
  let parents = new Map();

  // Keep the switch and its hint together. On phones they scroll with the fields.
  function placeSwitcher() {
    const inHeader = wide.matches && kind.value === "root" && !switcher.hidden;
    if (switcher.parentElement === (inHeader ? header : fields)) return;
    const focused = switcher.querySelector(":focus");
    if (inHeader) header.insertBefore(switcher, header.querySelector("[data-close]"));
    else fields.prepend(switcher);
    focused?.focus();
  }
  wide.addEventListener("change", placeSwitcher);

  function selectedParent(controls) {
    return parents.get(controls.editing?.parent_id || parent.value);
  }

  function updatePreview(controls) {
    const child = kind.value === "child";
    const parentInfo = child ? selectedParent(controls) : null;
    const colorId = child ? parentInfo?.color_id : controls.selectedColor();
    controls.renderPreview(child ? "Название подкатегории" : "Название категории", colorId);
    const previewType = preview.querySelector("[data-preview-type]");
    previewType.textContent = child ? "" : (spending.value ? spending.selectedOptions[0].textContent : "");
    previewType.hidden = !previewType.textContent;
    preview.querySelector("[data-preview-branch]").hidden = !child;
    form.querySelector("[data-inherited-type]").textContent = parentInfo?.spending_type_label || "—";
    form.querySelector("[data-inherited-color]").textContent = parentInfo ? `От категории «${parentInfo.name}»` : "—";
    inheritedSwatch.hidden = !controls.setColor(inheritedSwatch, parentInfo?.color_id);
    return child ? Boolean(parentInfo) : Boolean(spending.value && colorId);
  }

  function updateKind(value, controls) {
    kind.value = value;
    dialog.dataset.kind = value;
    const child = value === "child";
    const noun = child ? "подкатегорию" : "категорию";
    title.textContent = `${controls.editing ? "Редактировать" : "Создать"} ${noun}`;
    name.placeholder = child ? "Например, Доставка еды" : "Например, Образование";
    switcher.hidden = Boolean(controls.editing);
    placeSwitcher();
    form.querySelector("[data-edit-actions]").hidden = !controls.editing;
    for (const mode of modes) {
      mode.setAttribute("aria-pressed", String(mode.dataset.kind === value));
      mode.disabled = mode.dataset.kind === "child" && !parents.size;
    }
    form.querySelector("#category-parent-hint").hidden = Boolean(parents.size);
    form.querySelector("[data-parent-field]").hidden = !child || Boolean(controls.editing);
    form.querySelector("[data-locked-parent-field]").hidden = !child || !controls.editing;
    form.querySelector("[data-locked-parent]").textContent = child && controls.editing ? selectedParent(controls)?.name || "" : "";
    parent.disabled = !child || Boolean(controls.editing);
    parent.required = child && !controls.editing;
    envelopes.show(child, selectedParent(controls));
    spending.disabled = child;
    spending.required = !child;
    for (const color of colors) {
      color.disabled = child;
      color.required = !child;
    }
    for (const section of form.querySelectorAll("[data-root-only]")) section.hidden = child;
    form.querySelector("[data-child-only]").hidden = !child;
  }

  function setSelectDefault(select, value) {
    for (const option of select.options) option.defaultSelected = option.value === value;
    select.value = value;
  }

  const controls = setupCatalogueForm(dialog, {
    recordKey: "category",
    previewSelector: "[data-category-preview]",
    triggerSelector: "[data-category-url]",
    urlAttribute: "data-category-url",
    feedbackSelector: "[data-category-feedback]",
    refreshSelector: "[data-category-refresh]",
    openErrorSelector: ".category-open-error",
    unavailableMessage: "Категория больше недоступна. Правки остались в форме. Обновите данные.",
    extraFields: ["parent_id", "spending_type", "envelope_choice"],
    confirmReassignment: envelopes.confirm,
    knownField(fieldName, state) {
      if (fieldName === "envelope_choice") return true;
      if (kind.value === "root") return fieldName === "color_id" || fieldName === "spending_type";
      return !state.editing && fieldName === "parent_id";
    },
    prepareDraft(data, state) {
      parents = new Map(data.parents.map(item => [item.id, item]));
      parent.replaceChildren(new Option("Выбери категорию", "", true, true));
      for (const item of parents.values()) parent.add(new Option(item.name, item.id));
      setSelectDefault(parent, state.editing?.parent_id ?? "");
      setSelectDefault(spending, state.editing?.spending_type ?? "");
      envelopes.prepare(data);
      kind.defaultValue = state.editing?.parent_id ? "child" : "root";
      updateKind(kind.defaultValue, state);
    },
    updatePreview,
  });

  parent.addEventListener("change", () => envelopes.show(true, selectedParent(controls)));
  for (const mode of modes) mode.addEventListener("click", () => {
    if (controls.editing || mode.disabled || controls.refreshRequired) return;
    controls.clearErrors();
    updateKind(mode.dataset.kind, controls);
    controls.refreshValidation();
  });
})();
