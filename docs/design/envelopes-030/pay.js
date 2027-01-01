(() => {
  const $ = selector => document.querySelector(selector);
  const params = new URLSearchParams(location.search);
  const view = params.get("view") || "match";
  const root = document.documentElement;
  root.dataset.theme = params.get("theme") === "dark" ? "dark" : "light";
  $("#theme").onclick = () => root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
  document.querySelectorAll("[data-view]").forEach(button => {
    button.onclick = () => location.search = "?view=" + button.dataset.view + "&theme=" + root.dataset.theme;
  });
  if (["edit","delete"].includes(view)) return window.openCorrection(view);
  const bills = [
    {id:"rent", name:"Квартплата", due:300000, date:"5 марта · оплачено 4 000 ₽ из 7 000 ₽"},
    {id:"net", name:"Интернет", due:80000, date:"10 марта"},
    {id:"power", name:"Электричество", due:120000, date:"15 марта"}
  ];
  const money = n => (n/100).toLocaleString("ru-RU") + " ₽";
  const form = $("#expense-form");
  const input = $("#amount");
  const dialog = $("#expense-dialog");
  const choice = form.elements.remaining;
  let pinned = bills.find(b => b.id === view);
  if (["partial","later","close","over"].includes(view)) pinned = bills[1];
  let ignore = view === "plain";
  input.value = pinned && pinned.id === view ? pinned.due/100 : view === "over" ? 950 :
    ["match","plain"].includes(view) ? 800 : 600;
  if (["later","close"].includes(view)) choice.value = view;
  function refresh() {
    const raw = input.value.replace(/\s/g,"").replace(",",".");
    const amount = /^\d{1,9}(\.\d{0,2})?$/.test(raw) ? Math.round(Number(raw)*100) : 0;
    const matches = bills.filter(b => b.due === amount);
    const bill = pinned || (!ignore && matches.length === 1 && matches[0]);
    const diff = bill ? bill.due - amount : 0;
    $("#linked").hidden = !bill;
    $("#choose").hidden = !!bill;
    $("#origin").textContent = pinned ? "Выбран" : bill ? "Подсказка по сумме" : "Не выбран";
    if (bill) {
      $("#billName").textContent = bill.name;
      $("#due").textContent = "До " + bill.date;
      $("#billAmount").textContent = money(bill.due);
    }
    $("#difference").hidden = !diff || !amount;
    $("#decision").hidden = diff <= 0;
    $("#deltaLabel").textContent = diff > 0 ? "Осталось оплатить" : "Переплата";
    $("#delta").textContent = money(Math.abs(diff));
    $("#effect").textContent = diff < 0 ? "Платёж закроется. Переплата не переносится на следующий месяц." :
      choice.value === "later" ? "Останется доплатить " + money(diff) + " до " + bill.date.split(" ·")[0] + "." :
      choice.value === "close" ? "Платёж закроется. Из конверта спишется только " + money(amount) + "." : "";
    $("[data-projected]").textContent = money(450000 - amount);
    $("#limit").hidden = amount <= 450000;
    $("#limit").textContent = "В этом примере доступно 4 500 ₽. Покрытие дефицита показано отдельно.";
    form.querySelectorAll("[type=submit]").forEach(b => b.disabled = !amount || amount > 450000 || (diff > 0 && !choice.value));
    return {bill,amount,diff};
  }
  function resetChoice() {
    for (const radio of choice) radio.checked = false;
    refresh();
  }
  input.oninput = resetChoice;
  $("#decision").onchange = refresh;
  $("#detach").onclick = () => { pinned = null; ignore = true; resetChoice(); $("#choose").focus(); };
  $("#account").onchange = e => $("#account + strong").textContent = e.target.value;
  $("#category").onclick = () => {
    $("#categories").hidden = !$("#categories").hidden;
    $("#category").setAttribute("aria-expanded",String(!$("#categories").hidden));
  };
  $("#categories").onclick = e => {
    if (!e.target.matches("button")) return;
    $("#sub").textContent = e.target.textContent;
    $("#category").click();
    $("#category").focus();
  };
  function renderOptions() {
    $("#options").replaceChildren();
    for (const bill of bills) {
      if (!bill.name.toLowerCase().includes($("#search").value.trim().toLowerCase())) continue;
      const button = document.createElement("button");
      button.type = "button";
      button.innerHTML = "<span>" + bill.name + "<small>" + bill.date + "</small></span><b>" + money(bill.due) + "</b>";
      if (bill.id === "rent") button.className = "late";
      button.onclick = () => {
        pinned = bill;
        $("#pick").close();
        resetChoice();
        $("#linkActions button").focus();
      };
      $("#options").append(button);
    }
    $("#empty").hidden = !!$("#options").childElementCount;
  }
  $("#search").oninput = renderOptions;
  function pick() {
    $("#search").value = "";
    renderOptions();
    $("#pick").showModal();
  }
  document.querySelectorAll("[data-pick]").forEach(b => b.onclick = pick);
  document.querySelectorAll("[data-exit]").forEach(b => b.onclick = () => dialog.close());
  form.onsubmit = e => {
    e.preventDefault();
    const {bill,amount,diff} = refresh();
    if (e.submitter?.disabled) return;
    dialog.close();
    $("#outcome").textContent = "Расход " + money(amount) + ". В «ЖКХ» осталось " + money(450000-amount) + ". " +
      (!bill ? "Расход без привязки." : bill.name + (diff > 0 && choice.value === "later" ?
        " · к доплате " + money(diff) : " · платёж закрыт."));
    $("#saved").showModal();
    if (e.submitter?.value === "again") $("#saved").onclose = () => location.search = "?view=new&theme=" + root.dataset.theme;
  };
  if (view === "new") input.value = "";
  refresh();
  dialog.showModal();
  $("#expense-title").focus();
  if (view === "picker") pick();
})();
