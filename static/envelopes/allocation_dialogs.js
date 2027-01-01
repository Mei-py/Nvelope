(() => {
  const prompt = document.currentScript.dataset.prompt;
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


  async function offer() {
    const csrf = document.querySelector("[name=csrfmiddlewaretoken]");
    if (!prompt || !csrf) return;
    const response = await fetch(prompt, {method:"POST", headers:{"X-CSRFToken":csrf.value}});
    if (!response.ok) return;
    const data = await response.json();
    if (!data.entries) return;
    const rows = data.entries.map(([amount, opening]) => [
      opening ? "Начальный остаток" : "Получен доход", Number(amount)
    ]);
    const previous = Math.round(Number(data.free)*100) - rows.reduce((sum,row)=>sum+Math.round(row[1]*100),0);
    show("Распределить деньги?", [
      ...rows, ...(data.recent ? [[previous < 0 ? "Покрыта нехватка" : "Было свободно", Math.abs(previous)/100]] : []),
      ["Доступно для распределения", Number(data.free), true],
      ["К пополнению на обязательные платежи за 30 дней", Number(data.need)]
    ], "Деньги уже на счёте. Распределить их можно и позже.",
    "Позже","Распределить сейчас",()=>location.assign(data.url));
  }
  offer().catch(()=>{ /* The distribution action remains available after a network error. */ });
  window.fundReview = (groups, available, done) => {
    const rows = Object.entries(groups).map(([label, amount])=>[label, Number(amount)]).filter(([, amount]) => amount > 0);
    const total = rows.reduce((sum, [, amount]) => sum + Math.round(amount * 100), 0);
    show("Проверить распределение", [
      ...rows, ["Всего в конверты", total / 100, true],
      ["Останется свободно", (Math.round(available * 100) - total) / 100]
    ], "Деньги поступят в конверты. Балансы счетов и статус оплаты не изменятся.",
    "Назад", "Подтвердить", done);
  };
})();
