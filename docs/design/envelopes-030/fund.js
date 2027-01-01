const $ = s => document.querySelector(s);
const params = new URLSearchParams(location.search);
const view = params.get("view");
const theme = document.documentElement.dataset;
function paint(t) {
  theme.theme = t;
  $("#theme").textContent = t === "dark" ? "Светлая тема" : "Тёмная тема";
}
paint(params.get("theme") === "dark" ? "dark" : "light");
$("#theme").onclick = () => paint(theme.theme === "dark" ? "light" : "dark");
const money = n => (n/100).toLocaleString("ru-RU") + " ₽";
const available = view === "short" ? 190000 : 1200000;
const period = $("#period"), end = $("#end");
const names = ["Обязательные","Повседневные","Резервные","Накопительные"];
const rows = [
  ["ЖКХ",4000,4500,0],["Страховка",0,0,0],["Продукты",3200,1800,1],
  ["Транспорт",700,500,1],["Здоровье",0,2000,2],["Отпуск",1000,8000,3]
].map(([name,spent,balance,group]) => ({name,spent:spent*100,balance:balance*100,group}));
const bills = [
  [305,0,"Квартплата · оплачено 4 000 ₽ из 7 000 ₽",3000],
  [310,0,"Интернет",800],[315,0,"Электричество",1200],[315,1,"Страховка",2800],
  [405,0,"Квартплата",7000],[410,0,"Интернет",800],[415,0,"Электричество",1200]
].map(([day,id,name,sum]) => ({day,id,name,sum:sum*100}));
const date = day => day%100 + (day<400 ? " марта" : " апреля");
const until = () => [408,331,430,Number(end.value.slice(5).replace("-",""))][period.selectedIndex];
const amount = r => Math.round(Number(r.field.value.replace(",", "."))*100) || 0;
function coverage(draft) {
  const pools = rows.map(r => r.balance + (draft ? amount(r) : 0));
  return bills.filter(b => b.day <= until()).map(b => {
    const covered = Math.min(b.sum,pools[b.id]);
    pools[b.id] -= covered;
    return {...b,covered,gap:b.sum-covered};
  });
}
function clear(r) {
  r.field.value = "";
  r.manual = false;
}
names.forEach((name,g) => {
  const section = document.createElement("section");
  section.className = "card";
  section.innerHTML = `<div class="card-heading"><h2><button aria-expanded="true">${name} <span>⌃</span></button></h2><button>Сбросить</button></div>
    <div><div class="line list-heading"><span>Конверт</span><span>${g===3?"Внесено за месяц":"Потрачено"}</span><span>Сейчас</span><span>К пополнению</span><span>Распределить, ₽</span><span>После распределения</span></div></div>`;
  $("#groups").append(section);
  const list = section.lastElementChild;
  const toggle = section.querySelector("h2 button");
  toggle.onclick = () => {
    list.hidden = !list.hidden;
    toggle.setAttribute("aria-expanded",String(!list.hidden));
    toggle.firstElementChild.textContent = list.hidden ? "⌄" : "⌃";
  };
  const group = rows.filter(r => r.group === g);
  section.querySelector(".card-heading>button").onclick = () => {group.forEach(clear); update();};
  group.forEach(r => {
    const el = document.createElement("div");
    el.className = "entry line";
    el.innerHTML = `<b>${r.name}</b><span data-title="${g===3?"Внесено":"Потрачено"}">${money(r.spent)}</span>
      <span data-title="Сейчас">${money(r.balance)}</span><span data-title="К пополнению">—</span>
      <label data-title="Распределить, ₽"><input inputmode="decimal" placeholder="0" aria-label="Распределить · ${r.name}"><small></small></label>
      <strong data-title="Будет"></strong>${g?"":"<details><summary></summary><section></section></details>"}`;
    list.append(el);
    r.el = el;
    r.field = el.querySelector("input");
    r.field.oninput = () => {
      const valid = /^\d{0,8}([,.]\d{0,2})?$/.test(r.field.value);
      if (!valid) r.field.value = r.last || "";
      r.last = r.field.value;
      r.manual = !!r.field.value;
      update();
    };
  });
});
function update() {
  end.hidden = period.selectedIndex !== 3;
  const valid = until() && (end.hidden || end.validity.valid);
  const before = valid ? coverage(false) : [];
  const after = valid ? coverage(true) : [];
  const used = rows.reduce((s,r)=>s+amount(r),0);
  const gap = after.reduce((s,b)=>s+b.gap,0);
  $("#free").textContent = money(available);
  $("#used").textContent = money(used);
  $("#left").textContent = money(available-used);
  $("#rest").classList.toggle("bad",used>available);
  $("#review").disabled = !used || used>available;
  $("#replace").hidden = !rows.some(r=>!r.group && r.manual);
  $("#fill").disabled = !valid;
  $("#range").textContent = valid ? "По " + date(until()) + " включительно · с просроченными платежами" : "Выбери дату с 10 марта по 30 апреля 2027 года";
  $("#tip").textContent = used>available ? "Лишние " + money(used-available) : !valid ? "Можно распределить вручную" :
    gap ? "На обязательные платежи не хватает " + money(gap) : "На все платежи в периоде хватит денег";
  $("#hint").textContent = used>available ? "Уменьши суммы, чтобы перейти к проверке." :
    !valid ? "Для подсказок выбери дату." : "Распределение пополнит конверты. Оплату запишешь отдельно.";
  rows.forEach((r,i)=>{
    const need = before.filter(b=>b.id===i).reduce((s,b)=>s+b.gap,0);
    const el = r.el;
    r.last = r.field.value;
    el.children[3].textContent = r.group || !valid ? "—" : money(need);
    el.querySelector("strong").textContent = money(r.balance+amount(r));
    el.querySelector("small").textContent = valid && !r.group && amount(r)>need ? "Сверх подсказки +" + money(amount(r)-need) : "";
    if (r.group) return;
    const items = after.filter(b=>b.id===i);
    el.querySelector("details").hidden = !items.length;
    const missing = items.reduce((s,b)=>s+b.gap,0);
    el.querySelector("summary").textContent = "Платежи ("+items.length+") · " + (missing ? "не хватает " + money(missing) : "всё покрыто");
    el.querySelector("section").innerHTML = items.map(b=>`<div class="spread"><span>${date(b.day)} · ${b.name}</span><b>Покрыто ${money(b.covered)} из ${money(b.sum)}${b.gap ? " · не хватает "+money(b.gap) : ""}</b></div>`).join("");
  });
}
function fill() {
  const eligible = rows.map(r => !r.group && (!r.manual || $("#overwrite").checked));
  rows.forEach((r,i)=>{if(eligible[i]) clear(r);});
  let free = Math.max(0,available-rows.reduce((s,r)=>s+amount(r),0));
  const pending = coverage(false).filter(b=>eligible[b.id] && b.gap);
  for (const day of new Set(pending.map(b=>b.day))) {
    const due = pending.filter(b=>b.day===day);
    const total = due.reduce((s,b)=>s+b.gap,0);
    const pool = Math.min(free,total);
    free -= pool;
    let extra = pool;
    for (const b of due) {
      b.share = Math.floor(pool*b.gap/total);
      b.rem = pool*b.gap%total;
      extra -= b.share;
    }
    due.sort((a,b)=>b.rem-a.rem || a.id-b.id).forEach((b,i)=>{
      const r = rows[b.id];
      r.field.value = String((amount(r)+b.share+Number(i<extra))/100).replace(".",",");
    });
  }
  $("#overwrite").checked = false;
  update();
}
$("#fill").onclick = fill;
period.onchange = () => {
  try { localStorage.setItem("fund-period",period.selectedIndex); } catch {}
  end.value = "";
  update();
};
end.onchange = update;
$("#reset").onclick = () => $("#clear").showModal();
$("#clear").onclose = () => {
  if ($("#clear").returnValue==="yes") {rows.forEach(clear); update();}
  $("#clear").returnValue="";
};
$("#review").onclick = () => {
  const totals = {};
  rows.forEach(r=>{if(amount(r)) totals[names[r.group]]=(totals[names[r.group]]||0)+amount(r)/100;});
  fundReview(totals,available/100,()=>location.href="fund-gallery.html");
};
if (!view) {
  try {period.selectedIndex = Number(localStorage.getItem("fund-period"));} catch {}
}
if (view==="march") period.selectedIndex=1;
if (view==="custom") period.selectedIndex=3;
update();
if (["filled","march","short","manual","over","pinned","review"].includes(view)) fill();
if (["filled","march","short"].includes(view)) $("details").open=true;
if (["manual","over","review","pinned"].includes(view)) {
  rows[0].field.value="8000";
  rows[0].manual=true;
  rows[2].field.value=view==="over"?"2000":"1000";
  update();
}
if (view==="review") $("#review").click();
if (["income","opening"].includes(view)) fundPrompt(view==="opening");
