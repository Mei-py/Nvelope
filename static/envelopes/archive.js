(() => {
  const table = document.querySelector(".archive-list");
  if (!table) return;
  const details = document.getElementById("envelope-details");
  const {request, errorMessage, showDetails, openLifecycle} = setupEnvelopeDetails(details, table);
  const search = document.querySelector(".archive-search input");
  const empty = document.querySelector(".archive-search ~ [role=status]");
  const alert = document.querySelector(".archive-search ~ [role=alert]");
  const rows = [...table.tBodies[0].rows];
  const normalize = value => value.trim().replace(/\s+/g, " ").toLocaleLowerCase("ru");
  let pending = false;

  function filter() {
    const query = normalize(search.value);
    for (const row of rows) {
      row.hidden = !normalize(row.querySelector(".archive-history").textContent).includes(query);
    }
    table.hidden = rows.every(row => row.hidden);
    empty.hidden = !table.hidden;
  }
  search.addEventListener("input", filter);
  filter();

  for (const row of rows) {
    const open = row.querySelector(".archive-history");
    const restore = row.querySelector(".archive-restore");
    function restoreEnvelope() {
      if (!pending) openLifecycle("restore", restore.dataset.lifecycleUrl, row);
    }
    restore.addEventListener("click", restoreEnvelope);
    open.addEventListener("click", async () => {
      if (pending) return;
      pending = true;
      alert.hidden = true;
      try {
        const {revision, envelope} = await request(open.dataset.details);
        if (String(revision) !== table.dataset.revision) {
          alert.textContent = "Бюджет изменился. Обнови страницу.";
          alert.hidden = false;
          return;
        }
        details.querySelector("[data-restore]").onclick = restoreEnvelope;
        showDetails(row, envelope);
      } catch (error) {
        alert.textContent = errorMessage(error);
        alert.hidden = false;
      } finally {
        pending = false;
      }
    });
  }
})();
