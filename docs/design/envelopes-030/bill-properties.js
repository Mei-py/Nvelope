// Independent March fixtures for the property editor review.
{
  const dialog = $("schedule");
  const form = dialog.querySelector("form");
  const save = form.querySelector("[type=submit]");
  const labels = {
    name: ["Изменить название платежа", "Новое название"],
    date: ["Перенести платёж", "Новая дата"],
    stop: ["Изменить периодичность", "Повторять"],
    start: ["Изменить периодичность", "Повторять"]
  };
  const origin = edit.querySelector(".context").cloneNode(true);
  $("origin").append(origin);
  const close = () => dialog.close();
  $("back").onclick = dialog.querySelector(".modal-close").onclick = close;
  let kind, field;
  function paint() {
    const start = kind === "start";
    const stop = kind === "stop";
    const all = form.elements.scope.value === "all";
    const forecast = $("forecast");
    const note = dialog.querySelector(".note");
    const ending = stop && field.value === "once";
    const unchanged = (start && field.value === "once") || (stop && !ending) ||
      (kind === "name" && field.value.trim() === "Интернет") ||
      (kind === "date" && field.value === "2027-03-10");
    const valid = field.validity.valid && field.value.trim() !== "";
    save.disabled = unchanged || !valid;
    save.textContent = ending ? "Убрать повторение" : "Сохранить";
    save.classList.toggle("btn-delete", ending);
    forecast.replaceChildren();
    if (!valid) {
      note.textContent = kind === "date" ? "В примере выберите дату в марте 2027 года." : "Введите название платежа.";
      return;
    }
    const selectedDay = kind === "date" ? field.valueAsDate.getUTCDate() : 10;
    for (let i=0; i<3; i++) {
      if (i && start && unchanged) break;
      const apply = !i || all;
      const day = apply ? Math.min(selectedDay, [31,30,31][i]) : 10;
      const row = document.createElement("div");
      row.className = "row";
      const date = document.createElement("time");
      date.textContent = day+" "+["марта","апреля","мая"][i];
      const name = document.createElement("span");
      name.textContent = kind === "name" && apply ? field.value.trim() : "Интернет";
      const price = document.createElement("b");
      price.textContent = ending && i ? "Отменён" : rub(i===1 && !start ? 50000 : 80000);
      if (kind === "name" && apply && !unchanged) name.className = "changed";
      if (kind === "date" && apply && !unchanged) date.className = "changed";
      if (ending && i) price.className = "stopped";
      if (start && i) price.className = "changed";
      row.append(date,name,price);
      forecast.append(row);
    }
    note.textContent = unchanged ? "Изменений нет." :
      kind === "name" ? (all ? "Прежнее название сохранится в истории до марта." : "С апреля снова будет «Интернет».") :
      kind === "date" ? (!all ? "Следующий платёж останется 10 апреля." :
      selectedDay === 31 ? "В апреле 30 дней. В мае платёж снова будет 31-го." : "Изменится день месяца. Скидка на апрель сохранится.") :
      ending ? "Платёж за март останется. Все следующие платежи, включая апрельский со скидкой, будут отменены." :
      "С 10 апреля платёж будет повторяться ежемесячно. Автоматического списания нет.";
  }
  function show(key, series = false) {
    kind = key;
    const [title,label] = labels[key];
    $("schedule-heading").textContent = title;
    $("property-label").textContent = label;
    $("property-label").htmlFor = "new-value";
    origin.querySelector("strong").textContent = "Интернет · 800 ₽";
    origin.querySelector("span.sub").textContent = "ЖКХ · 10 марта 2027 · "+(key==="start"?"Разовый":"Ежемесячно");
    const repeat = key==="start" || key==="stop";
    form.querySelector("[value=one]").nextElementSibling.querySelector("small").textContent =
      key==="date" ? "С апреля — по прежнему графику" : "10 марта 2027";
    form.querySelector("[value=all]").nextElementSibling.querySelector("small").textContent =
      key==="date" ? "Новый день месяца с марта 2027" : "Начиная с 10 марта 2027";
    form.querySelector("fieldset").hidden = repeat;
    form.elements.scope.value = series ? "all" : "one";
    field = document.createElement(repeat ? "select" : "input");
    field.id = "new-value";
    field.required = true;
    if (repeat) {
      field.add(new Option("Не повторять","once"));
      field.add(new Option("Ежемесячно","monthly"));
      field.value = key==="stop" ? "once" : "monthly";
    } else if (key==="name") {
      field.maxLength=70;
      field.value="Домашний интернет";
    } else {
      field.type="date";
      field.min="2027-03-01";
      field.max="2027-03-31";
      field.value="2027-03-31";
    }
    $("property").replaceChildren(field);
    paint();
    dialog.showModal();
    $("schedule-heading").tabIndex=-1;
    $("schedule-heading").focus();
  }
  form.oninput=paint;
  form.onsubmit=e=>{
    e.preventDefault();
    if(save.disabled) return;
    const title=document.createElement("h3");
    title.textContent="Результат примера · ЖКХ";
    $("result").className="projection";
    const copy=$("forecast").cloneNode(true);
    copy.removeAttribute("id");
    for(const row of copy.children) row.className="line";
    $("result").replaceChildren(title,copy);
    close();
  };
  document.querySelectorAll("[data-property]").forEach(b=>b.onclick=()=>show(b.dataset.property));
  const view=query.get("view");
  if(Object.hasOwn(labels,view)) show(view,query.get("scope")==="all");
}
