const $ = id => document.getElementById(id);
const query = new URLSearchParams(location.search);
const edit = $("edit"), cancel = $("cancel");
const internet = {name:"Интернет",day:10,values:[80000,50000,80000],paid:0};
const rent = {name:"Квартплата",day:5,values:[700000,700000,700000],paid:400000};
const rub = value => (value/100).toLocaleString("ru-RU")+" ₽";
const amount = () => Math.round(Number($("sum").value.replace(",","."))*100);
let bill;
function months(values, change, closing) {
  const box=document.createElement("div");
  box.className="months";
  values.forEach((v,i)=>{
    const col=document.createElement("div");
    const title=document.createElement("small");
    title.textContent=["Март","Апрель","Май"][i];
    const value=document.createElement("b");
    value.textContent=v===null?(i===0 && bill.paid?"Закрыт":"Отменён"):rub(v);
    if(v!==bill.values[i] && change) value.className=closing?"stopped":"changed";
    col.append(title,value);
    box.append(col);
  });
  return box;
}
function projection(view) {
  const closing=view===cancel;
  const all=view.querySelector("form").elements.scope.value==="all";
  const values=bill.values.slice();
  const valid=$("sum").validity.valid && amount()>bill.paid;
  const submit=view.querySelector("[type=submit]");
  submit.disabled=!closing && !valid;
  const box=view.querySelector(".projection");
  if(submit.disabled) {
    box.textContent=bill.paid?"Введите сумму больше уже оплаченных "+rub(bill.paid)+".":"Введите положительную сумму с точностью до копейки.";
    return;
  }
  values[0]=closing?null:amount();
  if(all) {
    values[2]=values[0];
    if(closing || bill!==internet) values[1]=values[0];
  }
  if(closing) submit.textContent=all?"Прекратить серию":"Отменить платёж";
  const heading=document.createElement("h3");
  heading.textContent=closing?"После отмены":"После сохранения";
  const note=document.createElement("p");
  note.className="note";
  note.textContent=closing
    ?(bill.paid?"Из "+rub(bill.values[0])+" уже оплачено "+rub(bill.paid)+". Остаток "+rub(bill.values[0]-bill.paid)+" будет закрыт. ":"")+
      (all?"Новых платежей с "+bill.day+" марта не будет.":"Следующий платёж — "+bill.day+" апреля, "+rub(values[1])+".")
    :bill===internet?"На апрель задана отдельная сумма — 500 ₽. Она сохранится.": "За март уже оплачено "+rub(bill.paid)+". Останется доплатить "+rub(values[0]-bill.paid)+".";
  box.replaceChildren(heading,months(values,true,closing),note);
  return values;
}
function openDialog(view,all=false) {
  const closing=view===cancel;
  view.querySelector("form").elements.scope.value=all?"all":"one";
  view.querySelector("[data-name]").textContent=bill.name+" · "+rub(bill.values[0]);
  view.querySelector("[data-info]").textContent="ЖКХ · "+bill.day+" марта 2027 · Ежемесячно";
  view.querySelector("[data-once]").textContent=bill.day+" марта 2027";
  view.querySelector("[data-series]").textContent=closing?"Прекратить серию с "+bill.day+" марта":"Начиная с "+bill.day+" марта 2027";
  projection(view);
  view.showModal();
  view.querySelector("h2").tabIndex=-1;
  view.querySelector("h2").focus();
}
function start(data,demo=false) {
  bill=data;
  $("sum").value=demo?"1000":String(bill.values[0]/100).replace(".",",");
  openDialog(edit,demo && query.get("scope")==="all");
}
for(const view of [edit,cancel]){
  view.oninput=()=>projection(view);
  view.querySelectorAll("[data-close]").forEach(b=>b.onclick=()=>view.close());
  view.querySelector("form").onsubmit=e=>{
    e.preventDefault();
    const values=projection(view);
    if(!values) return;
    bill.values=values;
    const heading=document.createElement("h3");
    heading.textContent=bill.name+" · "+(view===cancel?"Отмена подтверждена":"Сумма сохранена");
    $("result").className="projection";
    $("result").replaceChildren(heading,months(values));
    $(bill===rent?"rent":"internet").disabled=values[0]===null;
    cancel.close();
    edit.close();
  };
}
$("stop").onclick=()=>openDialog(cancel);
$("internet").onclick=()=>start(internet);
$("rent").onclick=()=>start(rent);
$("theme").onclick=()=>document.documentElement.dataset.theme=document.documentElement.dataset.theme==="dark"?"light":"dark";
document.documentElement.dataset.theme=query.get("theme")==="dark"?"dark":"light";
if(["edit","partial","cancel"].includes(query.get("view"))){
  bill=query.get("view")==="partial"?rent:internet;
  if(query.get("view")==="edit") start(bill,true);
  else openDialog(cancel,query.get("scope")==="all");
}
