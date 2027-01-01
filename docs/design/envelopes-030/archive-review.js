const archiveCases=["archive","links","unlink","outgoing","incoming"];
const archiveSplit=[[6,7000],[7,1000],[4,2000]];
const billsToMove=[
  ["Квартплата","5 января · оплачено 2 000 из 7 000 ₽",500000],
  ["Интернет","18 января · 800 ₽",80000],
  ["Электричество","20 января · 1 200 ₽",120000]
];
let archiving,targets;
function setupArchive(key){
  archiving=archiveCases.includes(key);
  targets=key==="archive"?["","",""]:["6",key==="unlink"?"none":"7","6"];
  envelopes.length=6;
  $("title").textContent=archiving?"Перенести остаток":"Перераспределить средства";
  $("fromLabel").textContent=archiving?"Шаг 1 из 2 · Распредели весь остаток":"Откуда";
  $("sumLabel").textContent="Всего к перераспределению";
  $("save").textContent=archiving?"К платежам":"Перераспределить";
}
function prepareSource(){
  source=5;
  envelopes[5][0]="ЖКХ";
  envelopes[5][1]=10000;
  envelopes.push(["Дом",0,"Обязательные","#008b85",envelopes[5][4]],
    ["Связь",0,"Обязательные","#356aa8","M2 9Q12 0 22 9M5 13Q12 6 19 13M8 16Q12 12 16 16M12 20h.1"]);
}
function archiveTotal(remaining){
  $("sumLabel").textContent=remaining>0?"Осталось перенести":"К переносу";
  if(remaining>0) $("total").textContent=money(remaining);
  if(remaining!==0) $("save").disabled=true;
}
function pair(label,value,cls=""){
  return `<div class="pair"><span>${label}</span><b class="${cls}">${value}</b></div>`;
}
function breakdown(){
  return rows.map(({id,value})=>pair(id===free?"В свободные средства":"В «"+envelopes[id][0]+"»",money(value))).join("");
}
function finish(){
  $("review").close();
  dialog.close();
}
function openReview(key){
  const history=key==="outgoing"||key==="incoming";
  const review=$("review");
  review.querySelector(".modal-close").onclick=finish;
  review.oncancel=e=>{e.preventDefault();finish()};
  if(history) showHistory(key==="incoming");
  else showLinks();
  if(!review.open) review.showModal();
  review.querySelector(".modal-close").focus();
  $("reviewBody").scrollTop=0;
}
function showLinks(){
  $("reviewTitle").textContent="Архивировать «ЖКХ»?";
  const choices=[6,7,1,3].map(id=>`<option value="${id}">${envelopes[id][0]}</option>`).join("");
  $("reviewBody").innerHTML=`
    <strong>Шаг 2 из 2 · Проверь перенос</strong>
    <div class="sheet stack">${pair("Остаток ЖКХ","10 000 ₽ → 0 ₽")}${breakdown()}</div>
    <div class="stack"><h3>Регулярные платежи</h3>
    <p class="subtle">Выбери конверт для неоплаченного остатка и следующих платежей. Прошлые расходы останутся в «ЖКХ».</p></div>
    ${billsToMove.map(([name,detail],i)=>`
      <div class="assignment rule">
        <div><label for="bill${i}">${name}</label><br><small>${detail}</small></div>
        <div class="field"><div class="control"><select id="bill${i}" required>
          <option value="" disabled>Выбери конверт</option>${choices}<option value="none">Без привязки</option>
        </select></div></div>
      </div>`).join("")}
    <div class="stack sheet">
      <small>Проверка платежей до 31 января включительно</small>
      <div id="coverage" class="stack" aria-live="polite"></div>
    </div>
    <label class="choice" id="acceptGap" hidden><input type="checkbox" id="ack">Продолжить, несмотря на нехватку</label>
    <p class="subtle">История сохранится. «ЖКХ» исчезнет из избранного. Привязки категорий снимутся.</p>`;
  $("reviewFooter").innerHTML='<button class="btn btn-secondary" type="button" id="back">Назад</button><button type="button" class="btn" id="archiveNow">В архив</button>';
  $("back").onclick=()=>{$("review").close();$("save").focus()};
  $("archiveNow").onclick=()=>openReview("outgoing");
  targets.forEach((value,i)=>{
    const field=$("bill"+i);
    field.value=value;
    field.onchange=()=>{targets[i]=field.value;checkLinks()};
  });
  checkLinks();
}
function checkLinks(){
  const amounts=envelopes.map((_,id)=>balance(id));
  rows.forEach(({id,value})=>amounts[id]+=value);
  let missing=0;
  const lines=[];
  targets.forEach((value,i)=>{
    if(!value) return;
    const [name,,due]=billsToMove[i];
    const used=value==="none"?0:Math.min(due,amounts[value]);
    if(value!=="none") amounts[value]-=used;
    missing+=due-used;
    if(used<due) lines.push(pair(name+(value==="none"?" · без привязки":""),money(due-used),"notice"));
  });
  const pending=targets.filter(t=>!t).length;
  $("coverage").innerHTML=pending?"Выбери конверт или «Без привязки» для каждого платежа.":
    missing?pair("Не покрыто из конвертов",money(missing),"notice")+lines.join(""):
    pair("К оплате за январь",money(700000),"positive")+'<small>На все три платежа хватает денег. Остаток по квартплате — 5 000 ₽.</small>';
  $("acceptGap").hidden=!!pending || !missing;
  $("ack").checked=false;
  $("archiveNow").disabled=!!pending||!!missing;
  $("ack").onchange=()=>{$("archiveNow").disabled=!$("ack").checked};
}
function showHistory(incoming){
  const amount=incoming?rows.find(row=>row.id===6).value:1000000;
  $("reviewTitle").textContent=incoming?"Дом":"ЖКХ · В архиве";
  $("reviewBody").innerHTML=`
    <div class="sheet pair">
      <div><small>Остаток</small><div class="big">${incoming?money(amount):"0 ₽"}</div></div>
      <div><small>Потрачено за январь</small><div class="big">${incoming?"0 ₽":"2 000 ₽"}</div></div>
    </div>
    <div class="pair"><h3>История движений</h3><span class="subtle">Январь 2027</span></div>
    <details open class="rule">
      <summary class="pair"><span><strong>${incoming?"Из «ЖКХ»":"Перераспределение"}</strong><br>
      <small>15 января · 14:30 · ${incoming?"Перераспределение":"Архивация"}</small></span>
      <b class="${incoming?"positive":"problem"}">${incoming?"+":"−"}${money(amount)}</b></summary>
      <div class="stack sheet">
        ${pair("Всего из «ЖКХ»","10 000 ₽")}
        ${breakdown()}
        <span class="subtle" id="note"></span>
      </div>
    </details>
    ${incoming?"":'<div class="rule">'+pair("Квартплата","−2 000 ₽","problem")+'<small>5 января · Частичная оплата</small></div>'}
    <div class="rule">${pair("На начало месяца",incoming?"0 ₽":"12 000 ₽")}</div>`;
  $("note").textContent=$("comment").value;
  $("note").hidden=!$("comment").value;
  $("reviewFooter").innerHTML='<button type="button" class="btn" id="done">Закрыть</button>';
  $("done").onclick=finish;
}
