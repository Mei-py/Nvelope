// Fictional balances and payment dates for the January 28 review.
let openingGap;
function configure(key){
  openingGap=["gap","both"].includes(key)?300000:0;
  envelopes[free][1]=openingGap?0:4000;
  envelopes[1][1]=["deficit","gap"].includes(key)?-2000:5000;
  envelopes[5][0]=key==="bills"?"ЖКХ":"Дом";
  envelopes[5][1]=key==="bills"?10000:7000;
  $("period").selectedIndex=0;
  $("end").value="";
  $("period").onchange=$("end").oninput=update;
  return key==="bills"?5:0;
}

function project(changes,total){
  let covered=0,deficit=0;
  const notes=[];
  for(const [id,[name]] of envelopes.entries()){
    if(id===free || balance(id)>=0) continue;
    const incoming=changes.get(id)||0;
    deficit-=balance(id);
    if(!incoming) continue;
    const used=Math.min(incoming,-balance(id));
    covered+=used;
    const after=balance(id)+incoming;
    notes.push("«"+name+"» · На покрытие дефицита — "+money(used)+". "+
      (after<0?"Ещё не хватает "+money(-after):"На покупки останется "+money(after))+".");
  }
  const released=changes.get(free)||0;
  const net=balance(free)-openingGap+covered+released;
  const gap=Math.max(0,-net);
  changes.set(free,Math.max(0,net)-balance(free));
  if(openingGap && released){
    const used=Math.min(released,Math.max(0,openingGap-covered));
    if(used) notes.push("Из "+money(released)+" на покрытие нехватки пойдёт "+money(used)+
      (released>used?", в свободные средства вернётся "+money(released-used):". Свободных денег пока не останется")+".");
  }
  if(openingGap && !released && !covered) notes.push("После переноса нехватка в бюджете останется прежней.");
  $("effect").textContent=notes.join(" ");
  $("effect").hidden=!notes.length;
  previewBills(total);
  function comparison(name,before,after){
    if(!before && !after) return "";
    return `<span>${name}</span><span class="amount">${money(before)}</span><span>→</span>
      <b class="amount ${after?"problem":"change"}">${money(after)}</b>`;
  }
  return comparison("Дефицит конвертов",deficit,deficit-covered)+
    comparison("Нехватка в бюджете",openingGap,gap);
}

function previewBills(total){
  const active=!archiving && source===5 && envelopes[5][0]==="ЖКХ";
  $("bills").hidden=!active;
  $("end").disabled=!active || !!$("period").value;
  $("customWrap").hidden=$("end").disabled;
  $("agree").checked=false;
  if(!active) return;
  const until=$("period").value || $("end").value;
  const valid=until && $("end").checkValidity();
  const due=[
    ["2027-01-30","Электричество",120000],
    ["2027-02-05","Квартплата",700000],
    ["2027-02-15","Интернет",80000],
    ["2027-02-28","Электричество",120000]
  ].filter(([date])=>valid && date<=until);
  let cash=balance(source),missing=0;
  const lines=[];
  for(const [date,name,amount] of due){
    const before=Math.max(0,cash);
    cash-=amount;
    const shortage=Math.max(0,amount-Math.max(0,before-total));
    if(!shortage) continue;
    missing+=shortage;
    const day=new Date(date+"T12:00").toLocaleDateString("ru-RU",{day:"numeric",month:"long"});
    lines.push(`<div><span>${name} · ${day}</span><b>${money(shortage)}</b></div>`);
  }
  const safe=Math.max(0,cash);
  $("safe").textContent=valid?"Без ущерба для платежей можно взять "+money(safe)+".":"Выбери дату с 28 января по 28 февраля 2027 г.";
  $("billAlert").hidden=!missing;
  $("billAlert").innerHTML="<strong>На платежи не хватит "+money(missing)+"</strong>"+lines.join("");
  const confirm=total>safe && !!missing;
  $("accept").hidden=!confirm;
  const invalid=$("save").disabled || !valid;
  $("save").disabled=invalid || confirm;
  $("agree").onchange=()=>{$("save").disabled=invalid || (confirm && !$("agree").checked)};
}
