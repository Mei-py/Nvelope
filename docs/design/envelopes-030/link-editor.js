// Standalone review fixture. Offline snapshots from shared/palette.json and the home icon group.
const linkColors = [
  ["#FFCAB0","#FFBB9A","#D99275","#FFBFA0","#E7AD91","#CA8367","Peach"],
  ["#FF8F74","#FF7755","#C6604B","#FF8566","#E97053","#B75B48","Papaya"],
  ["#E27164","#DC6054","#B24E44","#DD7267","#D76257","#AE4F46","Coral"],
  ["#FF7089","#FF516F","#C6435F","#FF627D","#E94E6A","#B7405B","Watermelon"],
  ["#F15256","#EA3E42","#BE3235","#DC5156","#D83F44","#AF3337","Scarlet"],
  ["#C74255","#C12E43","#9C2536","#B74355","#AF2F43","#8E2636","Garnet"],
  ["#A73454","#9E1F42","#801935","#9A3754","#902242","#751C35","Cherry"],
  ["#873D55","#7A2843","#632036","#7D3E55","#6F2943","#5A2136","Wine"],
  ["#AB5F59","#993C34","#783332","#A35048","#8D3A35","#703131","Brick"],
  ["#AB5C43","#A24B2F","#833D26","#9D5A45","#934832","#773A29","Cinnamon"],
  ["#FFECAF","#FFE799","#CEB574","#FFE89F","#E7D490","#BCA267","Vanilla"],
  ["#EEF064","#E9EC38","#BABC27","#EAED44","#D3D938","#A8AB21","Lemon"],
  ["#CFF561","#C4F33E","#99BE39","#CAF451","#B4E13E","#8EB138","Citron"],
  ["#FFE448","#FFDC14","#CFAC0F","#FFDE22","#E7CA18","#BE9B0D","Sunshine"],
  ["#F8C238","#F6B100","#CB8C00","#F7B60F","#DFA406","#BA7F00","Honey"],
  ["#B68C24","#AC8014","#8B6810","#B58E2B","#AC8116","#8B6812","Amber"],
  ["#FFC483","#FFB768","#C69159","#FFBE77","#E9AA64","#B78756","Apricot"],
  ["#FFAB61","#FF9335","#D57427","#FF9941","#E78936","#C56922","Mango"],
  ["#D57E2A","#C97014","#A35B10","#CF7E31","#C8721C","#A25C17","Tangerine"],
  ["#EC6D2A","#E35C14","#B84B10","#E46F31","#E15F1C","#B64D17","Orange"],
  ["#CDECB0","#BFE69A","#92BA72","#C3E8A0","#AED391","#81AA63","Pistachio"],
  ["#90E96D","#78E44D","#5FB345","#86E75F","#6FD34B","#59A743","Kiwi"],
  ["#7C9E2D","#719218","#5C7613","#799D34","#6C901F","#577519","Lime"],
  ["#696F20","#606611","#49500D","#757A30","#686D21","#53571B","Olive"],
  ["#5AA343","#4A9A31","#3C7D28","#59A246","#499734","#3B7A2A","Grass"],
  ["#2FA758","#199C46","#147E39","#32A65D","#1C994B","#177C3D","Clover"],
  ["#378A60","#227E4F","#1C6640","#36835F","#21764E","#1B603F","Forest"],
  ["#4BE0A6","#24D992","#1FAB79","#3ADD9D","#22C98A","#1E9F73","Jade"],
  ["#057950","#006E47","#005638","#0A825E","#057655","#045E44","Emerald"],
  ["#3B6A5C","#104938","#103D35","#285B4C","#104638","#103A34","Malachite"],
  ["#72EFDB","#53ECD3","#43B9AB","#64EED7","#4DDBC5","#3FACA1","Aquamarine"],
  ["#25A479","#149A6D","#107D58","#29A57C","#14996F","#107C5A","Mint"],
  ["#1EA2A2","#0D9898","#0B7B7B","#23A3A5","#109698","#0D7A7B","Turquoise"],
  ["#38DFF3","#0CD8F0","#0DAAC1","#24DCF2","#0CC8E0","#0D9EB5","Cyan"],
  ["#2698A6","#0F8D9D","#0C727F","#278F9E","#108394","#0D6A78","Lagoon"],
  ["#2B7775","#156966","#115553","#2C7271","#166362","#12504F","Pine"],
  ["#83B8A9","#68A996","#53867C","#77B2A1","#609E8E","#4E7E76","Eucalyptus"],
  ["#AFC3AB","#9EB698","#7C907E","#A8BDA2","#91A990","#738777","Sage"],
  ["#83ACB8","#689AA9","#537B8B","#77A4B2","#60909F","#4E7383","Monsoon"],
  ["#40688A","#2C587E","#244766","#3E6484","#2A5477","#224460","Storm"],
  ["#AFE4FF","#98DCFF","#6FB0D6","#9EDEFF","#8ACAEC","#5FA0C6","Ice"],
  ["#67C5EF","#46B8EC","#3992BE","#59BFEE","#41ABDC","#3688B2","Surf"],
  ["#1A9DD1","#0991C8","#0775A2","#1E9CCD","#0C8FC5","#0A74A0","Sky"],
  ["#2496EE","#0D88E6","#0B6EBA","#258DDD","#0E81DA","#0B68B1","Azure"],
  ["#91ADFF","#799BFF","#607CCC","#86A5FF","#7091ED","#5974BF","Cornflower"],
  ["#4472EB","#3063E9","#2750BD","#426EDB","#2E5ED7","#254CAE","Cobalt"],
  ["#3F56BC","#2B44B5","#233793","#3E55B1","#2943A9","#213689","Sapphire"],
  ["#695DDD","#594CDA","#483EB1","#625BCF","#5249CA","#423BA4","Indigo"],
  ["#7D8FB2","#6076A1","#4D5F85","#7084AA","#596F98","#485A7E","Denim"],
  ["#415072","#172953","#152549","#2E3E64","#162951","#152447","Midnight"],
  ["#D9D6F1","#D1CDEE","#A3A2BF","#D6D2F0","#C0BEDE","#9797B4","Cloud"],
  ["#D0C3FF","#C3B2FF","#A08DDA","#C7B7FF","#B1A5EC","#937FCC","Lavender"],
  ["#A6A7F8","#9394F7","#7476C6","#9E9FF8","#878BE6","#6C6FBA","Periwinkle"],
  ["#9B81EC","#9175EC","#755FBF","#9580E5","#8A72E2","#705CB7","Lilac"],
  ["#CB9BFF","#C085FF","#966BCC","#C691FF","#B07DED","#8B64BF","Wisteria"],
  ["#924AF0","#8637EE","#6D2DC1","#874ADE","#7B37DB","#642DB1","Violet"],
  ["#B159D0","#A947CB","#893AA4","#A357C2","#9945BC","#7C3898","Amethyst"],
  ["#7E4394","#702F89","#5B266F","#75448D","#673081","#532768","Plum"],
  ["#AB96BC","#997FAD","#78668E","#A38CB5","#8D77A3","#706086","Heather"],
  ["#6C4B6E","#4C234E","#3E2046","#5E3960","#47244C","#3A2044","Aubergine"],
  ["#EEC5C6","#EAB8BA","#B69298","#ECBFC1","#D6ABAF","#A9888F","Powder"],
  ["#F9BDD8","#F7ABCD","#D382A8","#F7B0D0","#E09EBF","#C5739B","Sakura"],
  ["#DD6EA0","#D65D93","#AD4B77","#DB70A3","#D76198","#AE4F7B","Rose"],
  ["#FF8FCF","#FF76C4","#C65F9F","#FF84CA","#E96FB8","#B75A96","Peony"],
  ["#FF59A9","#FF3496","#C62D7C","#FF48A1","#E9338E","#B72C76","Azalea"],
  ["#EA3F7A","#E12A69","#B62255","#D54075","#D02C67","#A82453","Raspberry"],
  ["#E63CA6","#DD2699","#B31F7C","#D23E9E","#CD2994","#A62178","Fuchsia"],
  ["#DD51D4","#D43DCA","#AC31A4","#CA50C6","#C43EC0","#9F329C","Orchid"],
  ["#E7ADF2","#E29BEF","#B07CC0","#E5A5F1","#CF91DF","#A374B4","Hydrangea"],
  ["#B1337F","#A91E71","#89185C","#A3367B","#99216D","#7C1B58","Berry"],
  ["#EBE7DD","#E7E2D6","#B3B2AD","#E9E5DA","#D4D2C8","#A7A5A3","Pearl"],
  ["#F7DCC6","#F5D4BA","#BEA798","#F6D8C1","#E0C5AF","#B09C8F","Seashell"],
  ["#AC8F68","#A48258","#856947","#A98D69","#A0815B","#82684A","Sand"],
  ["#D4694C","#CF5939","#A8482E","#C2654D","#BC553A","#98452F","Terracotta"],
  ["#A47E68","#9A7058","#7D5B47","#977866","#8C6A56","#715646","Cocoa"],
  ["#775D55","#593930","#47312F","#6A4D45","#523831","#432F2E","Coffee"],
  ["#DDEEF4","#D5EAF2","#A6B8C2","#D9ECF3","#C3D9E2","#9AABB6","Frost"],
  ["#8494A1","#798796","#626D7A","#8595A5","#7A8B9C","#63717E","Steel"],
  ["#6B7D8F","#5B6F83","#4A5A6A","#657789","#55697D","#455565","Slate"],
  ["#545662","#424452","#353742","#505561","#3D4350","#313641","Graphite"]
];
const linkIcons = [
  ["Дом","M2 11 L12 2 L22 11 M5 9 L5 21 L10 21 L10 14 L14 14 L14 21 L19 21 L19 9"],
  ["Многоэтажка","M4 21 L4 3 L20 3 L20 21 Z M10 21 L10 16 L14 16 L14 21 M8 7 L9 7 M15 7 L16 7 M8 11 L9 11 M15 11 L16 11"],
  ["Ключ","M10 10 C9 5 12 2 16 2 C19.5 2 22 4.5 22 8 C22 12 19 15 14 14 L11 17 L8 17 L8 20 L6 22 L2 22 L2 18 Z M16.8 7.3 L17.2 6.9"],
  ["Диван","M5 10 L5 8 C5 6 6 5 8 5 L16 5 C18 5 19 6 19 8 L19 10 M2 12 C2 9 6 9 6 12 L6 14 L18 14 L18 12 C18 9 22 9 22 12 L22 16 C22 17.5 21 18 20 18 L4 18 C3 18 2 17.5 2 16 Z M5 18 L5 20 M19 18 L19 20 M12 5 L12 10"],
  ["Кровать","M3 19 L3 5 M3 16 L21 16 L21 19 M3 12 L21 12 L21 16 M4 8 L9 8 L9 12 M12 12 L12 7 L18 7 C20 7 21 8 21 10 L21 12"],
  ["Лампа","M4 13 L8 3 L16 3 L20 13 Z M12 13 L12 21 M7 21 L17 21 M17 13 L17 16"],
  ["Вода","M2 9 L14 9 C19 9 21 11 21 15 L16 15 C16 13 15 13 13 13 L2 13 M2 7 L2 15 M9 9 L9 4 M5 4 L13 4 M18.5 18 C14 23 23 23 18.5 18 Z"],
  ["Электричество","M14 2 L4 14 L11 14 L10 22 L20 10 L13 10 Z"],
  ["Отопление","M4 7 C4 4 8 4 8 7 L8 17 C8 20 4 20 4 17 Z M8 7 C8 4 12 4 12 7 L12 17 C12 20 8 20 8 17 M12 7 C12 4 16 4 16 7 L16 17 C16 20 12 20 12 17 M16 7 C16 4 20 4 20 7 L20 17 C20 20 16 20 16 17 M2 9 L4 9 M20 15 L22 15"],
  ["Стиральная машина","M4 2 L20 2 L20 22 L4 22 Z M4 8 L20 8 M8 5 L9 5 M15 5 L16 5 M16 15 C16 20.4 8 20.4 8 15 C8 9.6 16 9.6 16 15 Z"],
  ["Ремонт","M3 19 L13 9 L16 12 L6 22 Z M9 5 L12 2 C16 2 18 5 20 7 L22 9 L18 13 L15 10 L12 7 Z"],
  ["Уборка","M13 11 L20 2 M10 9 L16 13 L14 16 L8 12 Z M8 12 C7 14 5 16 2 16 C4 20 9 22 13 22 L14 16 M8 21 L10 18"]
];
function openLinkEditor(create = false) {
  const demo = window.demo;
  const dialog = document.createElement("dialog");
  dialog.id = "link-editor";
  dialog.className = "modal envelope-dialog appearance-editor";
  dialog.setAttribute("aria-labelledby","link-heading");
  const star = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="m12 2.5 3.04 6.14 6.78.99-4.91 4.77 1.16 6.75L12 17.96l-6.07 3.19 1.16-6.75-4.91-4.77 6.78-.99Z"/></svg>';
  const svg = i => '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+linkIcons[i][1]+'"/></svg>';
  dialog.innerHTML = `
  <div id="envelope-editor" data-mode="${create?"create":"edit"}">
  <form>
    <div class="modal-header">
      <h2 id="link-heading">${create?"Создать":"Редактировать"} конверт</h2>
      <button type="button" class="modal-close" aria-label="Закрыть">×</button>
    </div>
    <div class="modal-body">
      <div class="editor-columns">
        <div class="editor-fields">
          <div class="field"><label for="link-name">Название <span>*</span></label>
            <div class="control"><input id="link-name" value="ЖКХ" required maxlength="60"></div>
          </div>
          <div class="field"><label for="link-type">Тип конверта <span>*</span></label>
            <div class="control"><select id="link-type">
              <option value="required">Обязательный</option><option value="everyday">Повседневный</option>
              <option value="discretionary">Свободный</option><option value="reserve">Резервный</option>
              <option value="savings">Накопительный</option>
            </select></div>
          </div>
          <div class="field" hidden data-goal><label for="link-goal">Сумма цели, ₽</label>
            <div class="control"><input id="link-goal" inputmode="decimal" pattern="[0-9]+([,.][0-9]{1,2})?"></div>
          </div>
          <section class="subcategories" aria-label="Категории">
            <div class="subcategory-heading"><strong>Категории</strong><button type="button" data-child-add>＋ Добавить</button></div>
            <div class="subcategory-list"></div>
            <p class="envelope-hint" data-child-empty>Можно добавить сейчас или позже. Категории используют общий остаток конверта.</p>
            <div class="field" data-category-input hidden>
              <label for="category-draft">Название категории</label>
              <div class="control"><input id="category-draft" maxlength="100"></div>
              <div class="subcategory-actions"><button type="button" data-abort>Отмена</button><button type="button" data-apply>Готово</button></div>
            </div>
          </section>
          <div class="field envelope-description"><label for="link-description">Описание</label>
            <div class="control"><textarea rows="2" id="link-description" placeholder="Необязательно"></textarea></div>
          </div>
          <div id="linked-payments" class="link-title"><button type="button" data-pick aria-haspopup="dialog"></button></div>
          <div class="editor-preview live-preview">
            <h3>Предпросмотр</h3>
            <article class="card envelope-card">
              <div class="envelope-identity">
                <div class="envelope-icon" aria-hidden="true">
                <svg viewBox="0 0 68 48" class="envelope-paper">
      <defs>
        <linearGradient id="top-link" x2="0" y2="1">
          <stop stop-color="var(--flap)"/><stop offset="1" stop-color="var(--front)"/>
        </linearGradient>
        <linearGradient id="base-link" x2=".5" y2="1">
          <stop stop-color="var(--shadow)"/><stop offset="1" stop-color="var(--front)"/>
        </linearGradient>
      </defs>
      <rect width="68" height="48" rx="10" fill="url(#base-link)"/>
      <path d="M1 43 23 23H45L67 43Q65 48 58 48H10Q3 48 1 43" fill="var(--front)"/>
      <path d="M0 13 24 33Q34 41 44 33L68 13V10Q68 0 58 0H10Q0 0 0 10Z" fill="var(--shadow)" opacity=".8"/>
      <path d="M0 10 24 30Q34 38 44 30L68 10Q68 0 58 0H10Q0 0 0 10Z" fill="url(#top-link)"/>
      <path d="M1 11 24 30Q34 38 44 30L67 11" fill="none" stroke="white" stroke-opacity=".44" stroke-width="1.2"/>
    </svg>

                <svg class="envelope-glyph" viewBox="0 0 24 24">
                  <path stroke="#27354a" stroke-width="3.6"/><path stroke="white" stroke-width="1.85"/>
                </svg></div>
                <div class="envelope-title"><h3>ЖКХ</h3></div>
                <button type="button" class="envelope-star" aria-hidden="true" disabled>${star}</button>
              </div>
              <strong class="envelope-amount" style="--digits:7">${create?"0":"4 500"} ₽</strong>
              <p>Потрачено ${create?"0":"4 000"} ₽</p>
            </article>
          </div>
        </div>
        <div class="editor-design">
          <div class="field icon-picker"><label for="link-icon">Иконка <span>*</span></label>
            <div class="control"><button type="button" class="btn icon-trigger" id="link-icon" aria-expanded="false"></button></div>
            <div data-icons hidden></div>
          </div>
          <fieldset class="editor-palette">
            <legend><span>Цвет <span aria-hidden="true">*</span></span><span class="editor-palette-hint">Прокрути палитру · 80 цветов</span></legend>
            <div class="palette-wrap"><div class="palette"></div></div>
          </fieldset>
          <label class="choice envelope-pin">${star}<span>В избранное<small class="envelope-hint">Показывать на Главной</small></span><input type="checkbox" role="switch"></label>
        </div>
      </div>
    </div>
    <div class="modal-footer">
      ${create?"":'<div data-manage><button type="button" class="btn btn-secondary" disabled>В архив</button><button type="button" class="btn btn-danger" disabled>Удалить</button><small class="envelope-hint" data-delete-hint>Удаление недоступно из-за истории операций.</small></div>'}
      <button type="button" class="btn btn-secondary" data-cancel>Отмена</button>
      <button type="submit" class="btn">${create?"Создать":"Сохранить"}</button>
      ${create?'<button type="submit" class="btn btn-secondary" data-fund>Создать и пополнить</button>':""}
    </div>
  </form></div>`;
  const q = s=>dialog.querySelector(s);
  document.body.append(dialog);
  const name = q("#link-name"), type = q("#link-type");
  if (!create) name.value = document.getElementById("envTitle").textContent.trim() || "ЖКХ";
  let ids = create ? [] : [...demo.links];
  const known = new Set(demo.bills.map(b=>b.id));
  const colors = ["light-flap","light-front","light-shadow","dark-flap","dark-front","dark-shadow"];
  q(".palette").innerHTML=linkColors.map((c,i)=>
    '<label class="swatch" style="'+colors.map((k,j)=>"--"+k+":"+c[j]).join(";")+'">'+
    '<input type="radio" name="color" value="'+i+'" '+(i===32?"checked":"")+'>'+
    '<span class="swatch-color" aria-hidden="true"></span><span class="swatch-name">'+c[6]+'</span></label>'
  ).join("");
  const iconMenu = q("[data-icons]");
  let icon = 0;
  function paint() {
    q(".envelope-title h3").textContent=name.value.trim()||"Название";
    q(".envelope-star").setAttribute("aria-pressed",q(".envelope-pin input").checked);
    q(".envelope-icon").style.cssText=q(".swatch input:checked").parentElement.style.cssText;
    dialog.querySelectorAll(".envelope-glyph path").forEach(p=>p.setAttribute("d",linkIcons[icon][1]));
    q("#link-icon").innerHTML=svg(icon)+"<span>"+linkIcons[icon][0]+"</span>";
    [...iconMenu.children].forEach((el,i)=>el.setAttribute("aria-pressed",i===icon));
    dialog.querySelectorAll("[type=submit]").forEach(b=>b.disabled=!name.value.trim());
  }
  linkIcons.forEach(([label],i)=>{
    const b=document.createElement("button");
    b.type="button"; b.title=label; b.setAttribute("aria-label",label); b.innerHTML=svg(i);
    b.onclick=()=>{icon=i; paint(); q("#link-icon").click(); q("#link-icon").focus();};
    iconMenu.append(b);
  });
  q("#link-icon").onclick=()=>{
    iconMenu.hidden=!iconMenu.hidden;
    q("#link-icon").setAttribute("aria-expanded",!iconMenu.hidden);
  };
  const categories=create?[]:["Содержание жилья","Коммунальные услуги"];
  const draft=q("#category-draft");
  let editing=-1;
  function changeCategory(index){
    editing=index;
    draft.value=categories[index]||"";
    q("[data-category-input]").hidden=false;
    draft.focus();
  }
  function drawCategories(){
    const box=q(".subcategory-list");
    box.replaceChildren();
    box.hidden=!categories.length;
    q("[data-child-empty]").hidden=!!categories.length;
    categories.forEach((text,i)=>{
      const row=document.createElement("button");
      row.type="button";
      row.className="subcategory-row";
      row.innerHTML='<span class="subcategory-icon">'+svg(i===1?6:1)+'</span><span></span><span>›</span>';
      row.children[1].textContent=text;
      row.onclick=()=>changeCategory(i);
      box.append(row);
    });
  }
  q("[data-child-add]").onclick=()=>changeCategory(categories.length);
  q("[data-abort]").onclick=()=>{q("[data-category-input]").hidden=true;};
  q("[data-apply]").onclick=()=>{
    if(!draft.value.trim())return draft.focus();
    categories[editing]=draft.value.trim();
    q("[data-category-input]").hidden=true;
    drawCategories();
  };
  drawCategories();
  function list() {
    q("[data-pick]").textContent=ids.length?"Связанные платежи ("+ids.length+") ›":"＋ Привязать платёж";
  }
  q("[data-pick]").onclick=()=>demo.pick([...ids],selection=>{ids=[...selection];list();});
  let previous="required";
  type.onchange=()=>{
    const chosen=type.value, incompatible=["savings","reserve"].includes(chosen);
    const apply=()=>{
      previous=type.value=chosen;
      q("[data-goal]").hidden=!incompatible;
      q("#link-goal").required=chosen==="savings";
      q("#linked-payments").hidden=incompatible;
    };
    if(incompatible && ids.length) {
      type.value=previous;
      demo.conflict([...ids],()=>{ids=[]; list(); apply();});
    } else apply();
  };
  if (!create) {
    const savedType = document.getElementById("kind").textContent.trim();
    const saved = [...type.options].find(o=>o.textContent===savedType);
    if(saved) {type.value=saved.value; type.onchange();}
  }
  const cancel=()=>{
    if(ids.some(id=>!known.has(id))) demo.discard(ids,()=>dialog.close());
    else dialog.close();
  };
  dialog.oncancel=e=>{e.preventDefault();cancel();};
  q(".modal-close").onclick=q("[data-cancel]").onclick=cancel;
  dialog.onclose=()=>dialog.remove();
  q("form").oninput=paint;
  q("form").onsubmit=e=>{
    e.preventDefault();
    dialog.close();
    demo.save(ids,name.value.trim(),type.value);
  };
  list();paint();dialog.showModal();
  q(".palette").scrollTop=Math.max(0,q(".swatch input:checked").offsetParent.offsetTop-q(".palette").offsetTop-48);
}
