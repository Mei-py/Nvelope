// Shared editor for the overview and an unsubmitted envelope in an expense draft.
function setupEnvelopeAppearance(editor, duplicateName = () => false, children = null) {
  const form = editor.querySelector("form");
  const field = name => form.elements.namedItem(name);
  function amountText(value) {
    const [whole, fraction] = String(value).replace(",", ".").split(".");
    const digits = whole.replace(/\s/g, "").replace(/^0+(?=\d)/, "");
    return digits.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") +
      (Number(fraction) ? "," + fraction.padEnd(2, "0") : "");
  }
  const title = field("name");
  const type = field("envelope_type");
  const target = field("target_amount");
  const deadline = field("deadline");
  const favorite = field("is_favorite");
  const submit = form.querySelector("[type=submit]");
  const preview = form.querySelector(".envelope-card");
  const placeholder = preview.querySelector(".envelope-icon");
  const neutral = placeholder.style.cssText;
  const question = placeholder.querySelector(".envelope-glyph path").getAttribute("d");
  const hints = {
    required: "Для обязательных трат, например на жильё.",
    everyday: "Для ежедневных трат, например на продукты.",
    discretionary: "Для трат, которые можно отложить.",
    savings: "Для накоплений на цель. Срок необязателен.",
    reserve: "Для непредвиденных трат. Сумма цели необязательна.",
  };
  const description = field("description");
  const picker = form.querySelector(".editor-design .icon-trigger");
  const missing = form.querySelector("[data-missing]");
  const cleanName = value => value.trim().replace(/\s+/g, " ");
  const nameKey = value => cleanName(value).toLocaleLowerCase("ru");
  type.setAttribute("aria-describedby", form.querySelector("[data-type-hint]").id);

  function setErrors(errors) {
    const detail = {};
    for (const [key, values] of Object.entries(errors)) {
      if (field(key)) detail[key] = values.map(message => ({message}));
    }
    form.dispatchEvent(new CustomEvent("field-errors", {detail}));
    return form.querySelector("[aria-invalid=true]");
  }

  function draftErrors(name, amount) {
    const errors = {};
    const duplicate = name && duplicateName(nameKey(name), nameKey);
    if ([...name].length > Number(title.dataset.maxlength)) {
      errors.name = ["Сократи название до 100 символов."];
    } else if (duplicate) {
      errors.name = ["Конверт «" + name + "» уже есть. Введи другое название."];
    }
    if ([...description.value].length > Number(description.dataset.maxlength)) {
      errors.description = ["Сократи описание до 1 000 символов."];
    }
    if (amount) {
      const decimal = amount.replace(/\s/g, "").replace(",", ".");
      if (!/^(?:\d+|\d{1,3}(?:[ \u00a0\u202f]\d{3})+)(?:[.,]\d{1,2})?$/.test(amount)
          || Number(decimal) <= 0 || Number(decimal) >= 1e10) {
        errors.target_amount = ["Введи сумму от 0,01 до 9 999 999 999,99 ₽."];
      }
    }
    if (!deadline.disabled && !deadline.validity.valid) errors.deadline = ["Проверь дату."];
    return errors;
  }

  function syncForm() {
    const savings = type.value === "savings";
    const goal = savings || type.value === "reserve";
    form.querySelector("[data-type-hint]").textContent = hints[type.value] || "";
    form.querySelector("[data-target-fields]").hidden = !goal;
    form.querySelector("[data-target-required]").hidden = !savings;
    form.querySelector("[data-deadline]").hidden = !savings;
    target.required = savings;
    target.disabled = !goal;
    deadline.disabled = !savings;

    const name = cleanName(title.value);
    const color = form.querySelector(".swatch input:checked");
    const amount = goal ? target.value.trim() : "";
    const errors = draftErrors(name, amount);
    const needs = [];
    if (!name) needs.push("название");
    if (!type.value) needs.push("тип");
    if (savings && !amount) needs.push("сумму цели");
    if (!picker.value) needs.push("иконку");
    if (!color) needs.push("цвет");
    missing.hidden = !needs.length;
    missing.textContent = !name && !type.value && !color && !picker.value
      ? "Введи название и выбери тип, иконку и цвет."
      : "Укажи " + new Intl.ListFormat("ru").format(needs) + ".";
    const invalid = setErrors(errors);
    submit.disabled = Boolean(needs.length || invalid || children?.editing());

    const heading = preview.querySelector("h3");
    heading.textContent = heading.title = name || "Название конверта";
    const colors = color?.closest(".swatch").style.cssText || neutral;
    placeholder.style.cssText = colors;
    const path = picker.querySelector("path").getAttribute("d") || question;
    for (const glyph of placeholder.querySelectorAll(".envelope-glyph path")) glyph.setAttribute("d", path);
    if (children) children.setColor(colors);
    preview.querySelector(".envelope-star").setAttribute("aria-pressed", String(Boolean(favorite?.checked)));
    preview.querySelector("p").hidden = savings || Boolean(amount);
    const row = preview.querySelector(".envelope-target");
    row.hidden = !amount || Boolean(errors.target_amount);
    if (!row.hidden) row.querySelector("span").textContent = "Цель " + amountText(amount) + "\u00a0₽";
  }

  function fill(previous, group = "") {
    title.value = previous?.name || "";
    type.value = previous?.envelope_type || group;
    target.value = previous?.target_amount ? amountText(previous.target_amount) : "";
    deadline.value = previous?.deadline || "";
    description.value = previous?.description || "";
    if (favorite) favorite.checked = previous?.is_favorite || false;
    field("icon_id").value = previous?.icon_id || "";
    field("icon_id").dispatchEvent(new Event("change"));
    field("color_id").value = previous?.color_id || "";
    children?.load(previous?.subcategories || []);
    // The shared discard dialog compares the current controls against this draft.
    for (const control of form.querySelectorAll("input, textarea, select, .icon-trigger")) {
      control.dataset.initialValue = control.matches("[type=checkbox],[type=radio]") ?
        String(control.checked) : control.value;
    }
    syncForm();
    editor.showModal();
    title.focus({preventScroll: true});
    form.querySelector(".modal-body").scrollTop = form.scrollTop = 0;
    form.querySelector(".palette").scrollTop = 0;
  }
  field("icon_id").addEventListener("change", syncForm);
  target.addEventListener("blur", () => {
    if (target.value.trim() && !target.hasAttribute("aria-invalid")) {
      target.value = amountText(target.value.trim());
    }
  });
  return {fill, syncForm, setErrors, cleanName};
}
