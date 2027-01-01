(() => {
  const form = document.getElementById("distribution");
  if (!form?.querySelector("#review")) return;
  const $ = selector => form.querySelector(selector);
  const available = Number(form.dataset.free);
  const money = n => (n/100).toLocaleString("ru-RU") + " ₽";
  const period = $("#period"), end = $("#end");
  const rows = [...form.querySelectorAll(".allocation-entry")].map(el => ({
    el, id:el.dataset.id, field:el.querySelector("input"), balance:Number(el.dataset.balance),
  }));
  const amount = row => {
    const raw = row.field.value.trim().replace(/[ \u00a0\u202f]/g,"");
    if (!raw) return 0;
    return /^\d{1,10}([,.]\d{1,2})?$/.test(raw) ? Math.round(Number(raw.replace(",","."))*100) : NaN;
  };
  let timer, sequence = 0, remember = false, committing = false;
  function notice(title, hint="") {
    $("#tip").textContent = title;
    $("#hint").textContent = hint;
  }
  function totals() {
    let used = 0, invalid = false;
    for (const row of rows) {
      const n = amount(row);
      const bad = !Number.isFinite(n);
      row.field.setAttribute("aria-invalid",String(bad));
      invalid ||= bad;
      used += n || 0;
      row.el.querySelector("strong").textContent = bad ? "—" : money(row.balance+n);
      if (!row.field.disabled) row.el.querySelector("small").textContent = bad ? "Проверь сумму" :
        row.need != null && n > row.need ? "Сверх подсказки +" + money(n-row.need) : "";
    }
    $("#free").textContent = money(available);
    $("#used").textContent = money(used);
    $("#left").textContent = money(available-used);
    $("#rest").classList.toggle("bad",used>available);
    $("#review").disabled = committing || invalid || !used || used>available;
    $("#replace").hidden = !rows.some(r=>r.manual && r.need!=null);
    $("#fill").disabled = committing || invalid || (period.value==="custom" && (!end.value || !end.validity.valid));
    if (invalid) notice("Проверь суммы распределения");
    else if (used>available) notice("Лишние "+money(used-available),"Уменьши суммы, чтобы перейти к проверке.");
    return !invalid;
  }
  function showUnlinked(bills) {
    const section = $("#unlinked");
    section.hidden = !bills.length;
    const list = section.querySelector("div");
    const signature = JSON.stringify(bills);
    if (list.dataset.signature===signature) return;
    list.dataset.signature=signature;
    list.replaceChildren();
    section.querySelector("summary").textContent = "Без конверта · "+money(bills.reduce((sum,b)=>sum+b.amount,0));
    const targets = rows.filter(r=>r.el.dataset.type==="required");
    for (const bill of bills) {
      const line=document.createElement("div");
      line.className="allocation-spread";
      const label=document.createElement("span");
      label.textContent=bill.date+" · "+bill.name+" · "+money(bill.amount);
      line.append(label);
      if (targets.length) {
        const select=document.createElement("select"), link=document.createElement("button");
        select.setAttribute("aria-label","Конверт для "+bill.name);
        select.add(new Option("Выбрать конверт",""));
        targets.forEach(r=>select.add(new Option(r.el.querySelector("b").textContent,r.id)));
        link.type="button";
        link.textContent=bill.monthly ? "Привязать серию" : "Привязать платёж";
        link.disabled=true;
        select.onchange=()=>link.disabled=!select.value;
        link.onclick=()=>preview("link",{schedule:bill.id,target:select.value});
        line.append(select,link);
      } else {
        const note=document.createElement("small");
        note.textContent="Создай обязательный конверт, чтобы связать платёж.";
        line.append(note);
      }
      list.append(line);
    }
  }
  function display(data, filling) {
    form.elements.revision.value=data.revision;
    showUnlinked(data.unlinked);
    for (const r of rows) {
      if (filling) {
        if ($("#overwrite").checked && r.need!=null) r.manual=false;
        r.field.value = data.values[r.id]==null ? "" : String(data.values[r.id]/100).replace(".",",");
      }
      const items = data.bills.filter(b=>b.id===r.id);
      r.need = items.length ? items.reduce((s,b)=>s+b.need,0) : null;
      r.el.querySelector("[data-need]").textContent = r.need==null ? "—" : money(r.need);
      const details = r.el.querySelector("details");
      details.hidden = !items.length;
      const gap = items.reduce((s,b)=>s+b.gap,0);
      details.querySelector("summary").textContent = "Платежи ("+items.length+") · " + (gap ? "не хватает "+money(gap) : "всё покрыто");
      const list = details.querySelector("section");
      list.replaceChildren();
      for (const bill of items) {
        const line = document.createElement("div");
        line.className = "allocation-spread";
        const text = document.createElement("span"), sum = document.createElement("b");
        text.textContent = bill.date+" · "+bill.name+(bill.paid ? " · оплачено "+money(bill.paid) : "");
        sum.textContent = "Покрыто "+money(bill.covered)+" из "+money(bill.covered+bill.gap)+(bill.gap ? " · не хватает "+money(bill.gap) : "");
        line.append(text,sum);
        list.append(line);
      }
    }
    if (filling) $("#overwrite").checked=false;
    $("#range").textContent = data.until ? "По "+data.until+" включительно · с просроченными платежами" : "Выбери дату для подсказок";
    const gap = data.bills.reduce((s,b)=>s+b.gap,0);
    notice(!data.until || !data.bills.length ? "Можно распределить вручную" :
      gap ? "На обязательные платежи не хватает "+money(gap) : "На платежи обязательных конвертов хватит денег",
      data.unlinked.length ? "Без конверта · "+money(data.unlinked.reduce((sum,b)=>sum+b.amount,0)) :
      "Распределение пополнит конверты. Оплату запишешь отдельно.");
    totals();
  }
  async function send(url,body) {
    const response = await fetch(url,{method:"POST",body});
    if (!response.headers.get("Content-Type")?.includes("application/json")) throw Error("Обнови страницу.");
    const result = await response.json();
    if (!response.ok) throw Error(result.error || "Проверь данные.");
    return result;
  }
  function error(e) {
    notice("Распределение не выполнено", e instanceof TypeError ? "Проверь подключение и повтори попытку." : e.message);
    $(".allocation-banner").scrollIntoView({block:"center"});
  }
  async function commit(token) {
    if (committing) return;
    committing=true;
    totals();
    const body = new FormData();
    body.set("csrfmiddlewaretoken",form.elements.csrfmiddlewaretoken.value);
    body.set("token",token);
    try {
      const result = await send(form.dataset.confirm,body);
      location.assign(result.url);
    } catch (e) {
      committing=false;
      totals();
      error(e);
    }
  }
  async function preview(action="preview",params={}) {
    clearTimeout(timer);
    const number = ++sequence;
    if (!totals() || committing) return;
    const body = new FormData(form);
    for (const [key,value] of Object.entries(params)) body.set(key,value);
    body.set("action",action);
    if (remember) body.set("remember","1");
    for (const r of rows) {
      if (r.manual && !($("#overwrite").checked && r.need!=null)) body.set("manual_"+r.id,"1");
    }
    try {
      const result = await send(form.action,body);
      if (number!==sequence) {
        if (action==="link") {
          form.elements.revision.value=result.revision;
          preview();
        }
        return;
      }
      remember=false;
      display(result,action==="fill");
      if (result.token) window.fundReview(result.groups,available/100,()=>commit(result.token));
    } catch (e) {
      if (number===sequence) error(e);

    }
  }
  function clear(list) {
    for (const row of list) {
      row.field.value="";
      row.manual=false;
    }
    preview();
  }
  for (const group of form.querySelectorAll("#groups .card")) {
    const toggle = group.querySelector("h2 button"), list = group.lastElementChild;
    toggle.onclick=()=>{
      list.hidden=!list.hidden;
      toggle.setAttribute("aria-expanded",String(!list.hidden));
      toggle.firstElementChild.textContent=list.hidden?"⌄":"⌃";
    };
    group.querySelector("[data-clear]").onclick=()=>clear(rows.filter(r=>group.contains(r.el)));
  }
  for (const row of rows) {
    row.field.oninput=()=>{
      row.manual=!!row.field.value.trim();
      sequence++;
      clearTimeout(timer);
      if (totals()) {
        if (!$("#rest").classList.contains("bad")) notice("Проверяю платежи…");
        timer=setTimeout(()=>preview(),200);
      }
    };
  }
  const reset = document.getElementById("clear");
  $("#reset").onclick=()=>reset.showModal();
  reset.onclose=()=>{
    if (reset.returnValue==="yes") clear(rows);
    reset.returnValue="";
  };
  $("#fill").onclick=()=>preview("fill");
  form.onsubmit=e=>{e.preventDefault(); if (!$("#review").disabled) preview("review");};
  period.onchange=()=>{
    remember=true;
    end.hidden=period.value!=="custom";
    end.value="";
    preview();
  };
  end.onchange=()=>preview();
  end.hidden=period.value!=="custom";
  end.value="";
  preview();
  const target=rows.find(r=>r.id===form.dataset.selected);
  if (target) {
    const control=target.field.disabled ? target.el.querySelector("button") : target.field;
    control.focus({preventScroll:true});
    control.scrollIntoView({block:"center"});
  }
  addEventListener("pageshow",event=>{if(event.persisted) location.reload();});
})();
