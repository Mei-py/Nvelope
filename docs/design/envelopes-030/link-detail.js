// Standalone design fixture. No account data is read or changed.
(() => {
  const dialog = document.createElement("dialog");
  dialog.className = "modal";
  dialog.id = "link-detail";
  dialog.setAttribute("aria-labelledby", "link-detail-title");
  dialog.innerHTML = `
    <form method="dialog">
      <div class="modal-header">
        <span class="bill-icon"><svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M4 5v16l4-2 4 2 4-2 4 2V3l-4 2-4-2-4 2-4-2v2Z M8 10h8M8 14h5"/>
        </svg></span>
        <h2 tabindex="-1"><span id="link-detail-title"></span><span class="bill-subtitle"></span></h2>
        <button class="modal-close" aria-label="Закрыть">×</button>
      </div>
      <div class="modal-body">
        <div class="bill-line bill-date"><span></span><b></b></div>
        <section class="bill-breakdown" aria-label="Сумма и обеспечение"></section>
        <section class="bill-history"><h3>История оплат</h3></section>
        <section data-edit-list id="bill-edit-list" hidden>
          <h3>Что изменить?</h3>
          <a data-screen="name">Название</a>
          <a data-screen="edit">Сумму</a>
          <a data-screen="date">Дату платежа</a>
          <a data-screen="stop">Периодичность</a>
        </section>
        <p class="bill-tip" data-placeholder role="status" hidden></p>
      </div>
      <div class="modal-footer">
        <a class="btn btn-danger bill-cancel" data-screen="cancel">Отменить платёж</a>
        <button class="btn btn-secondary" type="button" id="link-detail-edit"
          aria-controls="bill-edit-list" aria-expanded="false">Редактировать</button>
        <button type="button" class="btn" data-pay>Оплатить</button>
      </div>
    </form>`;
  document.body.append(dialog);
  const find = selector => dialog.querySelector(selector);
  const menu = find("[data-edit-list]");
  const edit = find("#link-detail-edit");
  const pay = find("[data-pay]");
  const placeholder = find("[data-placeholder]");
  const money = n => n.toLocaleString("ru-RU") + " ₽";
  const historyList = find(".bill-history");
  const breakdown = find(".bill-breakdown");
  const addLine = (target, title, value, style = "") => {
    const line = document.createElement("div");
    line.className = ("bill-line " + style).trim();
    const label = document.createElement("span");
    label.textContent = title;
    const amount = document.createElement("strong");
    amount.textContent = money(value);
    line.append(label, amount);
    target.append(line);
  };
  function showMenu(active) {
    menu.hidden = !active;
    edit.textContent = active ? "Назад" : "Редактировать";
    edit.setAttribute("aria-expanded", String(active));
    historyList.hidden = active;
    breakdown.hidden = active;
    pay.hidden = active;
    placeholder.hidden = true;
    find(".modal-body").scrollTop = 0;
  }
  edit.onclick = () => {
    showMenu(menu.hidden);
    if (!menu.hidden) menu.querySelector("a").focus({preventScroll: true});
  };
  dialog.oncancel = event => {
    if (!menu.hidden) {
      event.preventDefault();
      showMenu(false);
      edit.focus();
    }
  };
  window.openBillDetail = (id = "net") => {
    const bill = window.demo.bills.find(item => item.id === id);
    if (!bill) return;
    const {name, day, amount} = bill;
    const paid = id === "rent" ? 4000 : 0;
    const due = amount - paid;
    const covered = window.demo.covered(id);
    const regular = bill.monthly !== false;
    find("#link-detail-title").textContent = name;
    find(".bill-subtitle").textContent = document.getElementById("envTitle").textContent+" · " + (regular ? "Ежемесячно" : "Разовый платёж");
    find(".bill-date span").textContent = day + " марта 2027";
    const status = find(".bill-date b");
    status.classList.toggle("late", day < 8);
    status.textContent = day < 8 ? "Просрочка " + (8-day) + " дн." : day === 8 ? "Сегодня" : "Ожидает оплаты";
    breakdown.replaceChildren();
    if (paid) {
      addLine(breakdown, "Сумма платежа", amount);
      addLine(breakdown, "Уже оплачено", paid);
    }
    addLine(breakdown, paid ? "Осталось оплатить" : "К оплате", due, "bill-due");
    addLine(breakdown, "Отложено", covered, "bill-funded");
    if (due > covered) addLine(breakdown, "Не хватает", due - covered, "bill-gap");
    historyList.replaceChildren(historyList.querySelector("h3"));
    if (paid) addLine(historyList, "5 марта 2027", paid);
    if (["net", "rent", "power"].includes(id)) {
      for (const month of ["февраля", "января"]) addLine(historyList, day+" "+month+" 2027", amount);
    } else {
      const empty = document.createElement("p");
      empty.className = "bill-tip";
      empty.textContent = "Пока нет оплат";
      historyList.append(empty);
    }
    pay.textContent = paid ? "Доплатить" : "Оплатить";
    pay.onclick = () => {
      if (["net", "rent", "power"].includes(id)) {
        location.href = "pay.html?view=" + id + "&theme=" + theme;
        return;
      }
      placeholder.hidden = false;
      placeholder.textContent = "Пример оплаты доступен для трёх исходных платежей ЖКХ.";
      placeholder.scrollIntoView({block:"nearest"});
    };
    const theme = document.documentElement.dataset.theme === "dark" ? "dark" : "light";
    for (const link of dialog.querySelectorAll("a[data-screen]")) {
      let view = link.dataset.screen;
      if (paid && view === "cancel") view = "partial";
      if (!regular && view === "stop") view = "start";
      link.href = "bill-series.html?view=" + view + "&theme=" + theme;
      link.onclick = event => {
        if (id !== "net" && view !== "partial") {
          event.preventDefault();
          placeholder.hidden = false;
          placeholder.replaceChildren("Этот сценарий показан на примере интернета. ");
          const example = document.createElement("a");
          example.href = link.href;
          example.textContent = "Открыть пример";
          placeholder.append(example);
          placeholder.scrollIntoView({block:"nearest"});
          example.focus();
        }
      };
    }
    showMenu(false);
    dialog.showModal();
    find("h2").focus();
  };
})();
