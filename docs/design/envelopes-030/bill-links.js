(() => {
  const $ = id => document.getElementById(id);
  const el = (tag,text,cls) => {
    const node=document.createElement(tag);
    node.textContent=text;
    if(cls) node.className=cls;
    return node;
  };
  const args=new URLSearchParams(location.search);
  const root=document.documentElement;
  root.dataset.theme=args.get("theme")==="dark"?"dark":"light";
  $("theme").onclick=()=>root.dataset.theme=root.dataset.theme==="light"?"dark":"light";
  const env=$("envelope-details");
  const rub=n=>n.toLocaleString("ru-RU")+" ₽";
  const bills=[
    {id:"rent",name:"Квартплата",day:5,amount:7000},
    {id:"net",name:"Интернет",day:10,amount:800},
    {id:"power",name:"Электричество",day:15,amount:1200},
    {id:"water",name:"Водоснабжение",day:20,amount:1000},
    {id:"mobile",name:"Мобильная связь",day:25,amount:500,owner:"Связь"}
  ];
  const original=["rent","net","power"];
  const find=id=>bills.find(b=>b.id===id);
  const due=b=>b.amount-(b.id==="rent"?4000:0);
  let balance,spent;
  function covered(id){
    const bill=find(id);
    const earlier=demo.links.map(find).filter(b=>b.day<bill.day).reduce((s,b)=>s+due(b),0);
    const same=demo.links.map(find).filter(b=>b.day===bill.day).reduce((s,b)=>s+due(b),0);
    return Math.min(due(bill),Math.max(0,Math.round((balance-earlier)*due(bill)*100/same)/100));
  }
  function show(dialog){
    dialog.showModal();
    const heading=dialog.querySelector("h2");
    heading.tabIndex=-1;
    heading.focus();
  }
  function modal(id,title,content,action,accept,back="Назад",danger=false){
    const dlg=document.createElement("dialog");
    dlg.className="modal links";
    dlg.id=id;
    dlg.setAttribute("aria-labelledby",id+"-title");
    dlg.innerHTML='<form><div class="modal-header"><h2></h2><button class="modal-close" type="button" aria-label="Закрыть">×</button></div><div class="modal-body"></div><div class="modal-footer"><button type="button" class="btn btn-secondary"></button><button type="submit" class="btn"></button></div></form>';
    const heading=dlg.querySelector("h2");
    heading.id=id+"-title";
    heading.textContent=title;
    const buttons=dlg.querySelectorAll("button");
    buttons[0].onclick=buttons[1].onclick=()=>dlg.close();
    buttons[1].textContent=back;
    buttons[2].textContent=action;
    if(danger) buttons[2].classList.add("btn-delete");
    dlg.querySelector(".modal-body").append(...content);
    dlg.querySelector("form").onsubmit=e=>{e.preventDefault();accept(dlg)};
    dlg.addEventListener("close",()=>dlg.remove(),{once:true});
    document.body.append(dlg);
    show(dlg);
    return dlg;
  }
  function confirm(id,title,lead,hint,action,done,danger=false){
    return modal(id,title,[el("strong",lead),el("p",hint,"line")],action,d=>{d.close();done()},"Назад",danger);
  }
  function unlink(id,callback){
    confirm("unlink","Отвязать платёж?","«"+find(id).name+"» больше не будет связан с конвертом «ЖКХ».",
      "Платёж и история оплат сохранятся. Деньги останутся в конверте.","Отвязать",callback,true);
  }
  function move(callback){
    confirm("move","Сменить конверт?","Мобильная связь · 500 ₽",
      "Сейчас платёж связан с конвертом «Связь». После сохранения он будет в «ЖКХ». Деньги между конвертами не переместятся.","Сменить",callback);
  }
  function conflict(ids,callback){
    const choices=el("div","","choices");
    choices.innerHTML='<label class="choice"><input name="how" type="radio" value="move" checked>Перенести в другой конверт</label><div class="field"><label for="other">Новый конверт</label><div class="control"><select id="other"><option>Дом</option><option>Обязательные расходы</option></select></div></div><label class="choice"><input name="how" type="radio" value="unlink">Отвязать платежи</label>';
    choices.onchange=()=>choices.querySelector(".field").hidden=choices.querySelector(":checked").value!=="move";
    modal("conflict","Изменить тип конверта?",[
      el("p","К этому типу нельзя привязать платежи. Выбери, что с ними сделать."),
      el("div",ids.map(id=>find(id).name).join(" · "),"line"),choices,
      el("p","Деньги и история оплат сохранятся.","hint")
    ],"Продолжить",d=>{d.close();callback()},"Назад");
  }
  function discard(ids,callback){
    const added=bills.filter(b=>b.fresh&&ids.includes(b.id));
    if(!added.length){callback();return}
    const dlg=modal("discard","Сохранить новые платежи?",[
      el("strong",added.map(b=>b.name).join(" · ")),
      el("p","Конверт не будет сохранён. Новые платежи можно оставить без привязки.","line")
    ],"Сохранить",d=>{added.forEach(b=>b.fresh=false);d.close();callback()},"Назад");
    const drop=el("button","Не сохранять","btn btn-danger");
    drop.type="button";
    drop.onclick=()=>{added.forEach(b=>bills.splice(bills.indexOf(b),1));dlg.close();callback()};
    dlg.querySelector(".modal-footer").prepend(drop);
  }
  function newBill(done){
    const fields=el("div","","choices");
    fields.innerHTML=`
    <div class="field"><label for="bill-name">Название платежа</label><div class="control"><input id="bill-name" required maxlength="70" value="Газ"></div></div>
    <div class="field"><label for="bill-for">Конверт</label><div class="control"><input readonly id="bill-for" value="ЖКХ"></div></div>
    <div class="field"><label for="bill-cost">Сумма, ₽</label><div class="control"><input type="number" inputmode="decimal" id="bill-cost" min="0.01" step="0.01" max="999999999" required value="650"></div></div>
    <div class="field"><label for="bill-day">Дата платежа</label><div class="control"><input type="date" id="bill-day" min="2027-03-01" max="2027-03-31" required value="2027-03-25"></div></div>
    <div class="field"><label for="bill-repeat">Повторять</label><div class="control"><select id="bill-repeat"><option>Не повторять</option><option selected>Ежемесячно</option></select></div></div>`;
    modal("new","Новый обязательный платёж",[fields,el("p","После создания платёж будет выбран в списке. Деньги останутся в конверте.","line")],"Создать",d=>{
      const name=$("bill-name").value.trim();
      if(!name)return;
      const b={id:"new"+Date.now(),name,amount:$("bill-cost").valueAsNumber,day:$("bill-day").valueAsDate.getUTCDate(),monthly:!!$("bill-repeat").selectedIndex,fresh:true};
      bills.push(b);d.close();done(b.id);
    },"Отмена");
  }
  function pick(ids,done){
    const selected=new Set(ids);
    const search=el("div","","field");
    search.innerHTML='<div class="control"><input type="search" aria-label="Найти платёж" placeholder="Найти платёж"></div>';
    const list=el("div","");
    const add=el("button","＋ Создать платёж","add");
    add.id="add-bill"; add.type="button";
    const dlg=modal("pick","Выбрать платежи",[search,list,add],"Выбрать",d=>{
      const finish=()=>{d.close();done([...selected])};
      const removed=ids.filter(id=>!selected.has(id));
      function next(){
        if(removed.length) unlink(removed.shift(),next);
        else if(selected.has("mobile")&&!ids.includes("mobile")) move(finish);
        else finish();
      }
      next();
    },"Отмена");
    function refresh(){
      list.replaceChildren();
      for(const b of bills.filter(b=>b.name.toLowerCase().includes(search.firstChild.firstChild.value.toLowerCase().trim()))){
        const label=el("label","","choice item");
        const check=document.createElement("input");
        check.type="checkbox"; check.value=b.id; check.checked=selected.has(b.id);
        const title=el("span",b.name);
        title.append(el("small",b.day+" марта · "+(b.owner?"Конверт «"+b.owner+"»":b.monthly===false?"Разовый":"Ежемесячно")));
        check.onchange=()=>{if(check.checked)selected.add(b.id);else selected.delete(b.id);count()};
        label.append(check,title,el("b",rub(b.amount))); list.append(label);
      }
      if(!list.children.length)list.append(el("small","Платежи не найдены"));
      count();
    }
    function count(){dlg.querySelector("[type=submit]").textContent="Выбрать ("+selected.size+")"}
    search.oninput=refresh;
    add.onclick=()=>newBill(id=>{
      selected.add(id);search.querySelector("input").value="";refresh();
      list.lastElementChild.querySelector("input").focus();
    });
    refresh();
  }
  function display(){
    $("empty").hidden=!!demo.links.length;
    $("summary").hidden=$("plus").hidden=!demo.links.length;
    $("balance").textContent=rub(balance);
    $("spent").textContent=rub(spent);
    $("history").textContent=spent?"5 марта · Квартплата · −4 000 ₽":"Расходов за март пока нет.";
    $("rows").replaceChildren();
    let total=0;
    for(const b of demo.links.map(find).sort((a,b)=>a.day-b.day)){
      const entry=el("div","","entry");
      const row=el("button","","item");row.type="button";
      const title=el("span",b.name+" ›");
      const partial=b.id==="rent";
      title.append(el("small",b.day+" марта"+(b.day<8?" · Просрочка "+(8-b.day)+" дн.":"")));
      if(partial)title.append(el("small","Оплачено 4 000 из 7 000 ₽"));
      const costs=el("b",(partial?"Доплатить ":"К оплате ")+rub(due(b)));
      const funded=covered(b.id);
      costs.append(el("small",funded===due(b)?"Всё отложено":"Отложено "+rub(funded),funded===due(b)?"enough":"gap"));
      row.append(title,costs);
      row.onclick=()=>openBillDetail(b.id);
      const pay=el("button",partial?"Доплатить":"Оплатить","btn btn-secondary");
      pay.type="button";
      pay.onclick=()=>{openBillDetail(b.id);$("link-detail").querySelector("[data-pay]").click()};
      entry.append(row,pay);
      $("rows").append(entry);
      total+=due(b);
    }
    const bar=el("progress");
    bar.max=total||1;bar.value=Math.min(total,balance);
    bar.setAttribute("aria-label","Доля отложенных средств");
    const bottom=el("div","Отложено "+rub(bar.value),"space");
    bottom.append(el("b",total>balance?"Не хватает "+rub(total-balance):"Всё отложено",total>balance?"gap":"enough"));
    $("summary").replaceChildren(el("b","Осталось оплатить "+rub(total)),bar,bottom);
    if(!env.open)show(env);
  }
  function save(ids,name="ЖКХ",type="required"){
    demo.links=[...ids];
    for(const id of ids){find(id).fresh=false;delete find(id).owner}
    $("envTitle").textContent=name;
    $("kind").textContent=({required:"Обязательный",everyday:"Повседневный",discretionary:"Свободный",reserve:"Резервный",savings:"Накопительный"})[type]||type;
    display();
  }
  const demo=window.demo={links:[],bills,covered,pick,unlink,conflict,save,discard};
  $("change").onclick=()=>openLinkEditor(false);
  $("plus").onclick=$("empty-add").onclick=()=>pick(demo.links,ids=>{
    for(const id of ids){find(id).fresh=false;delete find(id).owner}
    demo.links=ids;display();
  });
  document.querySelectorAll("[data-info]").forEach(b=>b.onclick=()=>modal("notice","Действие в макете",[el("p","В этом примере доступны выбор платежей и редактирование конверта.")],"Понятно",d=>d.close()));
  $("review").querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>{
    location.href="?view="+b.dataset.view+"&theme="+root.dataset.theme;
  });
  const start=args.get("view");
  balance=start==="create"?0:4500;
  spent=["empty","create"].includes(start)?0:4000;
  demo.links=spent?[...original]:[];
  const views={
    empty:display,full:display,create:()=>openLinkEditor(true),edit:()=>openLinkEditor(false),
    pick:()=>pick(demo.links,save),new:()=>newBill(id=>save([...original,id])),
    conflict:()=>conflict(original,()=>save([],"ЖКХ","reserve")),unlink:()=>unlink("net",()=>save(["rent","power"])),
    move:()=>move(()=>save([...original,"mobile"])),discard:()=>{
      bills.push({id:"gas",name:"Газ",day:25,amount:650,fresh:true});
      discard(["gas"],()=>{});
    },
    detail:()=>openBillDetail("net"),partial:()=>openBillDetail("rent"),
    menu:()=>{openBillDetail("net");$("link-detail-edit").click()}
  };
  if(Object.hasOwn(views,start)) views[start]();
})();
