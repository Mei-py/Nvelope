// Standalone March fixture. No account or allocation records are written.
(() => {
  const styles = document.createElement("style");
  styles.textContent = `
    #fund-dialog dl, #fund-dialog p { margin: 0; }
    #fund-dialog dl { display: grid; gap: var(--form-gap); }
    #fund-dialog dl div { display: flex; justify-content: space-between; gap: var(--card-gap); }
    #fund-dialog dt { overflow-wrap: anywhere; }
    #fund-dialog dd { margin: 0; font-weight: 700; white-space: nowrap; }
    #fund-dialog .fund-total {
      padding-top: var(--form-gap); border-top: 1px solid var(--border);
      color: var(--primary); font-weight: 700;
    }
    #fund-dialog p { color: var(--muted); font-size: .94rem; }
    #fund-dialog .modal-footer { flex-wrap: wrap; }
    @media (max-width: 410px) {
      #fund-dialog .modal-footer .btn { flex: 1 1 100%; }
    }
  `;
  document.head.append(styles);

  function show(title, rows, hint, cancel, action, confirm, defer) {
    if (document.querySelector("#fund-dialog")) return;
    const dialog = document.createElement("dialog");
    dialog.className = "modal";
    dialog.id = "fund-dialog";
    dialog.setAttribute("aria-labelledby", "fund-dialog-title");
    dialog.innerHTML = `
      <form method="dialog">
        <div class="modal-header">
          <h2 tabindex="-1" id="fund-dialog-title"></h2>
          <button type="submit" class="modal-close" aria-label="Закрыть" value="cancel">×</button>
        </div>
        <div class="modal-body"><dl></dl><p></p></div>
        <div class="modal-footer">
          <button type="submit" class="btn btn-secondary" value="cancel"></button>
          <button type="submit" class="btn" value="confirm"></button>
        </div>
      </form>`;
    const find = selector => dialog.querySelector(selector);
    find("h2").textContent = title;
    find("p").textContent = hint;
    find(".btn-secondary").textContent = cancel;
    find("[value=confirm]").textContent = action;
    for (const [label, amount, total] of rows) {
      const row = document.createElement("div");
      if (total) row.className = "fund-total";
      const term = document.createElement("dt");
      const value = document.createElement("dd");
      term.textContent = label;
      value.textContent = amount.toLocaleString("ru-RU", { maximumFractionDigits: 2 }) + " ₽";
      row.append(term, value);
      find("dl").append(row);
    }
    dialog.onclose = () => {
      dialog.remove();
      if (dialog.returnValue === "confirm") confirm?.();
      else defer?.();
    };
    document.body.append(dialog);
    dialog.showModal();
    find("h2").focus();
  }

  window.fundPrompt = opening => {
    show("Распределить деньги?", [
      [opening ? "Начальный остаток" : "Получен доход", 10000],
      ["Было свободно", 2000],
      ["Доступно для распределения", 12000, true],
      ["К пополнению на обязательные платежи за 30 дней", 10300]
    ], opening ? "Счёт уже создан. Деньги можно распределить позже." :
      "Доход уже зачислен. Деньги можно распределить позже.",
    "Позже", "Распределить сейчас", null, () => { location.href = "fund-gallery.html"; });
  };

  window.fundReview = (groups, available, done) => {
    const rows = Object.entries(groups).filter(([, amount]) => amount > 0);
    const total = rows.reduce((sum, [, amount]) => sum + Math.round(amount * 100), 0);
    show("Проверить распределение", [
      ...rows, ["Всего в конверты", total / 100, true],
      ["Останется свободно", (Math.round(available * 100) - total) / 100]
    ], "Деньги поступят в конверты. Балансы счетов и статус оплаты не изменятся.",
    "Назад", "Подтвердить", done);
  };
})();
