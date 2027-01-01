// Shared by the active overview and the read-only archive.
function setupEnvelopeDetails(details, page) {
  async function request(url, body, signal) {
    const response = await fetch(url, {
      method: body ? "POST" : "GET",
      headers: {"X-Requested-With": "XMLHttpRequest"},
      body,
      redirect: "error",
      signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(15000)]) : AbortSignal.timeout(15000),
    });
    if (response.status === 404) {
      throw new Error("Конверт недоступен. Обнови страницу.", {cause: response.status});
    }
    if (!response.ok && ![400, 409].includes(response.status)) throw new Error();
    const result = await response.json();
    if (!response.ok) {
      const error = new Error(Object.values(result.errors).flat().join(" "));
      error.fields = result.errors;
      throw error;
    }
    return result;
  }

  function errorMessage(error) {
    if (error.fields || error.cause === 404) return error.message;
    return "Нет ответа от сервера. Обнови страницу и проверь данные.";
  }

  function amountText(value) {
    const [whole, fraction] = String(value).replace(",", ".").split(".");
    const digits = whole.replace(/\s/g, "").replace(/^0+(?=\d)/, "");
    return digits.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") +
      (Number(fraction) ? "," + fraction.padEnd(2, "0") : "");
  }
  const rub = value => amountText(value) + "\u00a0₽";
  const loadHistory = setupEnvelopeHistory(details, request, rub);

  function appearance(container, colors, path) {
    const icon = container.querySelector(".envelope-icon");
    icon.style.cssText = colors;
    for (const glyph of icon.querySelectorAll(".envelope-glyph path")) {
      glyph.setAttribute("d", path);
    }
  }

  function copyIcon(source, destination) {
    appearance(destination, source.querySelector(".envelope-icon").style.cssText,
      source.querySelector(".envelope-glyph path").getAttribute("d"));
  }

  function progress(container, percent) {
    const row = container.querySelector("[data-goal-progress]");
    row.hidden = percent == null;
    if (row.hidden) return;
    row.querySelector("progress").value = percent;
    row.querySelector("b").textContent = percent + "%";
  }

  function showDetails(card, envelope) {
    const find = selector => details.querySelector(selector);
    copyIcon(card, details);
    find("[data-name]").textContent = envelope.name;
    find("[data-kind]").textContent = envelope.type_label + " конверт" + (envelope.archived ? " · В архиве" : "");
    find(".envelope-star")?.setAttribute("aria-pressed", String(envelope.is_favorite));
    find("[data-balance-label]").textContent = envelope.target_amount ? "Накоплено" : "Остаток";
    find("[data-balance]").textContent = rub(envelope.balance);
    const settle = find("[data-settle-deficit]");
    if (settle) {
      const deficit = String(envelope.balance).startsWith("-");
      find("[data-archive]").disabled = find("[data-top-up]").hidden = deficit;
      settle.hidden = !deficit;
      settle.dataset.settleDeficit = card.querySelector("[data-open-envelope]").dataset.settlementUrl;
      find("[data-settlement-error]").hidden = true;
    }
    find("[data-secondary]").hidden = !envelope.target_amount && envelope.spent == null;
    const due = envelope.deadline && new Date(envelope.deadline + "T12:00:00").toLocaleDateString(
      "ru", {day: "numeric", month: "short", year: "numeric"}).replace(/ г\.$/, "");
    const label = find("[data-secondary-label]");
    label.textContent = envelope.target_amount ? (due ? "Цель к " + due : "Цель") : label.dataset.spending;
    find("[data-secondary-value]").textContent = rub(envelope.target_amount ?? envelope.spent ?? 0);
    progress(details, envelope.progress);
    find("[data-description]").hidden = !envelope.description;
    find("[data-description]").textContent = envelope.description;
    if (find("[data-add-expense]")) find("[data-add-expense]").href = envelope.expense_url;
    details.showModal();
    loadHistory(envelope);
    find(".modal-body").scrollTop = 0;
  }

  details.querySelector("[data-secondary-label]").dataset.spending =
    details.querySelector("[data-secondary-label]").textContent;
  const openLifecycle = setupEnvelopeLifecycle(page, request, errorMessage, copyIcon, rub);
  return {request, errorMessage, amountText, rub, appearance, copyIcon, progress, showDetails, loadHistory, openLifecycle};
}
