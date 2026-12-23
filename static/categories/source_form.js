(() => {
  const dialog = document.getElementById("source-dialog");
  if (!dialog?.showModal) return;
  const form = dialog.querySelector("form");
  const title = dialog.querySelector("h2");
  const name = form.elements.namedItem("name");

  setupCatalogueForm(dialog, {
    recordKey: "source",
    previewSelector: "[data-source-preview]",
    triggerSelector: "[data-source-url]",
    urlAttribute: "data-source-url",
    feedbackSelector: "[data-source-feedback]",
    refreshSelector: "[data-source-refresh]",
    openErrorSelector: ".source-open-error",
    unavailableMessage: "Источник больше недоступен. Правки остались в форме. Обновите данные.",
    knownField: fieldName => fieldName === "color_id",
    prepareDraft(data, controls) {
      title.textContent = controls.editing ? "Редактировать источник дохода" : "Создать источник дохода";
      name.placeholder = "Например, Премия";
      form.querySelector("[data-edit-actions]").hidden = !controls.editing;
    },
    updatePreview(controls) {
      const colorId = controls.selectedColor();
      controls.renderPreview("Название источника", colorId);
      return Boolean(colorId);
    },
  });
})();
