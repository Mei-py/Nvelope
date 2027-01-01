for (const trigger of document.querySelectorAll("[data-settle-deficit]")) {
  const parent = trigger.closest("dialog");
  const region = parent || trigger.closest(".summary-balance, .allocation-entry");
  const target = region.querySelector("[data-deficit-target]");
  const alert = region.querySelector("[data-settlement-error]");
  trigger.addEventListener("click", async () => {
    const url = target?.value || trigger.dataset.settleDeficit;
    if (trigger.getAttribute("aria-busy") === "true") return;
    trigger.setAttribute("aria-busy", "true");
    if (target) target.disabled = true;
    alert.hidden = true;
    try {
      const response = await fetch(url, {redirect: "error", signal: AbortSignal.timeout(15000)});
      const data = await response.json();
      if (parent && (!parent.open || trigger.dataset.settleDeficit !== url)) return;
      if (!response.ok || !data.sources?.items.length) {
        alert.textContent = data.error || "Нет доступных средств для покрытия дефицита.";
        alert.hidden = false;
        return;
      }
      function payload() {
        const body = new FormData();
        body.set("csrfmiddlewaretoken", document.querySelector("#coverage-dialog [name=csrfmiddlewaretoken]").value);
        body.set("revision", data.revision);
        body.set("submission_key", data.submission_key);
        body.set("preview", "1");
        return body;
      }
      async function settle(chosen) {
        const body = payload();
        body.delete("preview");
        writeCoverage(body, chosen);
        const saved = await fetch(url, {
          method: "POST", body, redirect: "error", signal: AbortSignal.timeout(15000),
        });
        const result = await saved.json();
        if (!saved.ok || !result.ok) return result.error || "Проверь суммы и попробуй снова.";
      }
      openCoveragePicker({plan: data.sources, name: data.name, url, payload, settle});
    } catch {
      alert.textContent = "Не удалось загрузить источники. Попробуй ещё раз.";
      alert.hidden = false;
    } finally {
      trigger.removeAttribute("aria-busy");
      if (target) target.disabled = false;
    }
  });
}
