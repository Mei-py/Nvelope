const $ = id => document.getElementById(id);
const env = $("envelope-details"), bill = $("bill");
const args = new URLSearchParams(location.search);
const money = v => (v/100).toLocaleString("ru-RU") + " ₽";
const rows = [
  ["Квартплата",5,300000], ["Интернет",10,80000],
  ["Электричество",15,120000], ["Водоснабжение",20,100000]
];
function openView(view) {
  $("menu").style.visibility = "hidden";
  view.showModal();
  view.querySelector(".modal-header").tabIndex = -1;
  view.querySelector(".modal-header").focus();
}
function toggleTheme() {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
}
function info(text) {
  $("message").textContent=text;
  $("note").showModal();
}
function render() {
  const left=450000;
  const total=rows.reduce((sum,r)=>sum+r[2],0);
  $("due").textContent=money(total);
  $("gap").textContent="Не хватает "+money(total-left);
  env.querySelector("progress").max=total;
  env.querySelector("progress").value=left;
  $("bills").replaceChildren();
  rows.sort((a,b)=>a[1]-b[1]);
  for(const [name,day,amount] of rows) {
    const group=rows.filter(r=>r[1]===day);
    const need=group.reduce((v,r)=>v+r[2],0);
    const available=Math.max(0,450000-rows.filter(r=>r[1]<day).reduce((v,r)=>v+r[2],0));
    const share=Math.min(amount,Math.round(available*amount/need));
    const partial=name==="Квартплата" && day===5 && amount===300000;
    const row=document.createElement("div");
    row.className="bill";
    row.innerHTML='<div><b></b><small></small></div><output><span></span><small></small></output><button type="button" class="btn btn-secondary"></button>';
    row.querySelector("b").textContent=name;
    const date=row.querySelector("small");
    date.textContent=day+" января"+(day<8?" · Просрочка "+(8-day)+" дн.":"");
    if(day<8) date.className="late";
    row.querySelector("span").textContent=(partial?"Доплатить ":"К оплате ")+money(amount);
    const status=row.querySelector("output small");
    status.className=share===amount?"ok":"warn";
    status.textContent=share===amount?"Всё отложено":"Отложено "+money(share);
    if(partial) {
      const paid=document.createElement("small");
      paid.textContent="Оплачено 4 000 из 7 000 ₽";
      date.after(paid);
    }
    const button=row.querySelector("button");
    button.textContent=partial?"Доплатить":"Оплатить";
    button.onclick=()=>info(name+" · "+money(amount)+". Здесь откроется форма расхода. Её рассмотрим на этапе 5.3б.");
    $("bills").append(row);
  }
}
function preview(){
  const monthly=$("repeat").selectedIndex===1;
  $("dateLabel").textContent=monthly?"Первый платёж":"Дата платежа";
  const date=$("day").valueAsDate;
  if(!date || !monthly) {
    $("next").textContent=monthly?"Укажите дату первого платежа":"Разовый платёж";
    return;
  }
  const last = new Date(Date.UTC(date.getUTCFullYear(),date.getUTCMonth()+2,0));
  last.setUTCDate(Math.min(last.getUTCDate(),date.getUTCDate()));
  $("next").textContent="Следующий платёж — "+last.toLocaleDateString("ru-RU",{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"});
}
$("newBill").oninput=preview;
$("newBill").onsubmit=e=>{
  e.preventDefault();
  const amount=Math.round(Number($("cost").value.replace(",","."))*100);
  if(!amount||!$("label").value.trim()) return info("Введите название и положительную сумму.");
  const day=$("day").value;
  if(day.startsWith("2027-01-")) rows.push([$("label").value.trim(),Number(day.slice(-2)),amount]);
  bill.close();
  render();
  if(!env.open) openView(env);
  if(!day.startsWith("2027-01-")) info("В макете показаны только платежи января 2027 года.");
  else $("bills").lastElementChild.scrollIntoView({block:"nearest"});
};
$("add").onclick=()=>openView(bill);
for(const view of [env,bill]) view.onclose=()=>{
  if(!env.open && !bill.open) $("menu").style.visibility="visible";
};
document.querySelectorAll("[data-demo]").forEach(b=>b.onclick=()=>info("В этом макете можно добавить платёж. Остальные действия показаны для примера."));
if(args.get("theme")==="dark") toggleTheme();
render();
preview();
openView(args.get("view")==="create"?bill:env);
