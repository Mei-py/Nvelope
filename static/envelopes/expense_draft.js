(() => {
  const editor = document.querySelector("#envelope-editor");
  const form = editor.querySelector("form");
  const {fill, syncForm, cleanName} = setupEnvelopeAppearance(editor);
  let choose;
  window.openExpenseEnvelope = (draft, callback) => {
    choose = callback;
    form.reset();
    fill(draft);
  };
  form.addEventListener("input", syncForm);
  form.addEventListener("submit", event => {
    event.preventDefault();
    syncForm();
    if (!editor.open || form.querySelector("[type=submit]").disabled) return;
    const draft = {};
    for (const key of ["name", "envelope_type", "icon_id", "color_id", "target_amount", "deadline", "description"]) {
      const field = form.elements.namedItem(key);
      draft[key] = field.disabled ? "" : field.value.trim();
    }
    draft.name = cleanName(draft.name);
    draft.target_amount = draft.target_amount.replace(/\s/g, "").replace(",", ".");
    editor.close();
    choose(draft);
  });
})();
