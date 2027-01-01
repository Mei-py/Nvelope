const $ = id => document.getElementById(id);
const envelopes = [
  ["Отпуск",30000,"Накопительные","#008b85","M3 10l7 1 7-7q4-3 3 2l-6 7 1 7-2 1-3-6-4 3-3-1 4-4z"],
  ["Продукты",5000,"Повседневные","#1779b5","M2 4h3l3 12h10l3-9H6M9 20h1m7 0h1"],
  ["Здоровье",2000,"Резервные","#be4766","M12 21L3 12C-1 4 8 1 12 7c4-6 13-3 9 5Z"],
  ["Одежда",1000,"Свободные","#795cba","M8 3Q12 10 16 3l6 4-3 5-2-1v10H7V11l-2 1-3-5Z"],
  ["Свободные средства",4000,"","#007673","M4 6h15v14H4zM4 6l12-4v4M20 11h-6v4h6Z"],
  ["Дом",7000,"Обязательные","#ad601f","M2 11L12 3l10 8M5 10v11h14V10M10 21v-7h4v7"]
];
const free = 4;
const examples = {single:[[1,5000]],split:[[1,5000],[2,3000],[3,2000]],release:[[free,10000]],
  deficit:[[1,5000]],gap:[[1,2000]],both:[[free,4000]],bills:[[1,4000]]};
const money = cents => (cents/100).toLocaleString("ru-RU",{minimumFractionDigits:cents%100?2:0})+" ₽";
const balance = id => envelopes[id][1]*100;
const icon = id => {
  const [, , ,color,path] = envelopes[id];
  return `<svg viewBox="0 0 36 26" aria-hidden="true"><rect width="36" height="26" rx="5" fill="${color}"/>
  <path d="M1 5L18 18 35 5" stroke="white" opacity=".36" fill="none"/>
  <path transform="translate(9 4) scale(.75)" d="${path}" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
};
let source, rows;
function choice(id){
  return `<button type="button" class="pick">${icon(id)}<span>${envelopes[id][0]}</span><b>${money(balance(id))}</b><i></i></button>`;
}
function choose(index){
  const allowed = envelopes.map((_,id)=>id).filter(id=>id!==source && !rows.some(r=>r.id===id) && (index!==-1 || (id!==free && balance(id)>0)));
  $("pickTitle").textContent=index===-1?"Откуда взять деньги":"Куда направить деньги";
  $("query").value="";
  $("query").oninput=()=>{
    $("options").replaceChildren();
    for(const id of allowed){
      const [name,,group]=envelopes[id];
      if(!name.toLowerCase().includes($("query").value.trim().toLowerCase())) continue;
      $("options").insertAdjacentHTML("beforeend",(group?"<strong>"+group+"</strong>":"")+choice(id));
      $("options").lastElementChild.onclick=()=>{
        $("picker").close();
        if(index===-1) source=id;
        else if(index===rows.length) rows.push({id,value:0});
        else rows[index].id=id;
        draw();
        if(index===-1) $("source").firstElementChild.focus();
        else $("dest").children[index].querySelector("input").select();
      };
    }
    if(!$("options").children.length) $("options").textContent="Нет подходящих конвертов";
  };
  $("query").oninput();
  $("picker").showModal();
}
function update(){
  const total=rows.reduce((sum,r)=>sum+r.value,0);
  const remaining=balance(source)-total;
  $("save").disabled=remaining<0 || rows.some(r=>!r.value);
  $("warning").textContent=remaining<0?"Уменьши сумму на "+money(-remaining):"";
  $("warning").hidden=remaining>=0;
  $("total").textContent=money(total);
  const changes=new Map([[source,-total],...rows.map(r=>[r.id,r.value])]);
  const extra=project(changes,total);
  $("report").innerHTML='<span class="head">Остатки</span><span class="head amount">Сейчас</span><span></span><span class="head amount">Будет</span>';
  for(const [id,delta] of changes){
    $("report").insertAdjacentHTML("beforeend",`<div class="line">${icon(id)}<span>${id===free?"Свободно":envelopes[id][0]}</span></div>
    <span class="amount">${money(balance(id))}</span><span>→</span>
    <b class="amount ${delta>0?"change":""}">${money(balance(id)+delta)}</b>`);
  }
  $("report").insertAdjacentHTML("beforeend",extra);
  if(archiving) archiveTotal(remaining);
}
function draw(){
  $("source").innerHTML=choice(source);
  $("source").firstElementChild.onclick=()=>choose(-1);
  if(archiving) $("source").firstElementChild.disabled=true;
  $("dest").replaceChildren();
  rows.forEach((row,i)=>{
    const line=document.createElement("div");
    line.className="row";
    const name=envelopes[row.id][0];
    line.innerHTML=choice(row.id)+`<div class="field field-money"><div class="control"><input inputmode="decimal" aria-label="Сумма · ${name}" placeholder="0"><span class="currency">₽</span></div></div>
      <button type="button" class="link">Вся сумма</button>`+(rows.length>1?`<button type="button" class="remove" aria-label="Убрать · ${name}">×</button>`:"");
    $("dest").append(line);
    line.firstElementChild.onclick=()=>choose(i);
    const field=line.querySelector("input");
    const format=()=>field.value=row.value?money(row.value).slice(0,-2):"";
    format();
    field.oninput=()=>{
      const v=field.value.replace(/\s/g,"").replace(",",".");
      row.value=/^\d{1,8}(\.\d{0,2})?$/.test(v)?Math.round(Number(v)*100):0;
      field.setAttribute("aria-invalid",String(!!v&&!row.value));
      update();
    };
    field.onblur=format;
    line.querySelector(".link").onclick=()=>{
      row.value=Math.max(0,balance(source)-rows.reduce((sum,r)=>sum+(r===row?0:r.value),0));
      field.removeAttribute("aria-invalid");
      format();
      update();
    };
    if(rows.length>1) line.lastElementChild.onclick=()=>{rows.splice(i,1);draw();$("add").focus()};
  });
  $("add").disabled=rows.length===envelopes.length-1;
  update();
}
$("add").onclick=()=>choose(rows.length);
const dialog=$("move");
function show(key){
  $("status").textContent="";
  setupArchive(key);
  source=configure(key);
  if(archiving) prepareSource();
  rows=(archiving?archiveSplit:examples[key]).map(([id,rubles])=>({id,value:rubles*100}));
  $("comment").value=archiving?"Разделила расходы на дом и связь":"";
  $("scene").hidden=false;
  $("gallery").hidden=true;
  const device=innerWidth<=600?"phone":"desktop";
  $("scene").style.backgroundImage="url("+device+"-filled-"+document.documentElement.dataset.theme+".png)";
  draw();
  dialog.showModal();
  dialog.querySelector(".modal-close").focus();
  dialog.querySelector(".modal-body").scrollTop=0;
  if(archiving && key!=="archive") openReview(key);
}
dialog.onclose=()=>{$("scene").hidden=true;$("gallery").hidden=false};
dialog.querySelector(".modal-close").onclick=$("cancel").onclick=()=>dialog.close();
dialog.querySelector("form").onsubmit=e=>{
  e.preventDefault();
  if(archiving){openReview("links");return}
  $("status").textContent="Пример подтверждён на "+$("total").textContent+". Данные не сохранены.";
  dialog.close();
};
document.querySelectorAll("[data-case]").forEach(button=>button.onclick=()=>show(button.dataset.case));
$("theme").onclick=()=>{
  const dark=document.documentElement.dataset.theme==="dark";
  document.documentElement.dataset.theme=dark?"light":"dark";
  $("theme").textContent=dark?"Тёмная тема":"Светлая тема";
};
const [key,theme]=location.hash.slice(1).split("/");
if(theme==="dark") $("theme").click();
if(Object.hasOwn(examples,key)||archiveCases.includes(key)) show(key);
