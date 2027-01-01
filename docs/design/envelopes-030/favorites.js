const modal = document.querySelector('dialog')
const data = [
  ['Продукты',15000,'#2479bd','M2 3h3l3 13h11l3-9H6M10 20h.1M18 20h.1'],
  ['Транспорт',5000,'#378452','M5 18V5Q5 3 8 3H16Q19 3 19 5V18H5M5 11H19M7 18V21M17 18V21M9 15h.1M15 15h.1'],
  ['Досуг',-500,'#c14772','M3 5H21V9Q16 12 21 15V19H3V15Q8 12 3 9ZM14 6V8M14 11V13M14 16V18'],
  ['Здоровье',0,'#cb6134','M12 21L3 12C-2 4 8 0 12 7C16 0 26 4 21 12Z'],
  ['Дом и бытовые покупки',6000,'#008779','M2 11L12 2L22 11M5 9V21H10V14H14V21H19V9'],
  ['Отпуск',32000,'#8152c1','M2 11Q12 -4 22 11ZM12 3V1M12 11V19Q10 23 8 19'],
  ['Обучение',8000,'#236fa1','M2 4L12 6L22 4V19L12 21L2 19ZM12 6V21'],
  ['Подарки',3500,'#be4368','M2 8H22V12H2ZM4 12V21H20V12M12 21V8C0 8 7 -4 12 8C17 -4 24 8 12 8']
]
const safe = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const icon = i => '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="'+data[i][3]+'"/></svg>'
const money = i => '<strong style="color:'+(data[i][1]<0?'var(--expense)':'inherit')+'">'+data[i][1].toLocaleString('ru-RU').replace('-','−')+' ₽</strong>'
let slots
function reset(n){
  data.length=8
  slots=n===3?[0,null,2,null,4,null]:Array.from({length:6},(_,i)=>i<n?i:null)
  render()
}
function render(){
  all.textContent='Все конверты ('+data.length+') →'
  grid.innerHTML=slots.map((i,k)=>i===null?
    '<div class="paper blank"><button aria-label="Добавить на место '+(k+1)+'" class="tile" onclick="picker('+k+')">+</button></div>':
    '<div class="paper" style="--ink:'+data[i][2]+'"><button class="tile" onclick="details('+i+')">'+icon(i)+'<b>'+safe(data[i][0])+'</b>'+money(i)+'</button><button class="star" aria-label="Убрать из избранного '+safe(data[i][0])+'" onclick="toggle('+i+')">★</button></div>').join('')
}
function show(title,body,footer=''){
  heading.textContent=title
  warning.textContent=''
  content.innerHTML=body
  foot.innerHTML=footer
  foot.style.display=footer?'':'none'
  modal.querySelector('form').onsubmit=e=>e.preventDefault()
  if(!modal.open)modal.showModal()
  modal.querySelector('input, .modal-close').focus()
  content.querySelector('input')?.focus()
}
function toggle(i){
  const k=slots.includes(i)?slots.indexOf(i):slots.indexOf(null)
  if(k<0){
    warning.textContent='В избранном уже 6 конвертов. Сначала сними одну звёздочку.'
    warning.scrollIntoView({block:'nearest'})
    return
  }
  slots[k]=slots[k]===i?null:i
  render()
  if(modal.open){
    warning.textContent=''
    listRows(-1)
    document.getElementById('row'+i)?.focus()
  }else grid.children[k].firstElementChild.focus()
}
function picker(k){
  show(k===-2?'Все конверты':k<0?'Избранные конверты':'Выбрать конверт',
    '<small id="hint"></small><div class="field"><div class="control"><input type="search" id="query" aria-label="Поиск по названию" placeholder="Поиск по названию" oninput="listRows('+k+')"></div></div><div id="rows"></div>',
    k>=0?'<button class="btn" type="button" onclick="createAt('+k+')">＋ Создать конверт</button>':'')
  listRows(k)
}
function listRows(k){
  hint.textContent=k===-2?'Макет перехода в раздел «Конверты»':k<0?'Выбрано '+slots.filter(i=>i!==null).length+' из 6':'Место '+(k+1)+' из 6'
  rows.innerHTML=data.map(([name,,color],i)=>{
    const pinned=slots.includes(i)
    if((k>=0&&pinned)||!name.toLowerCase().includes(query.value.trim().toLowerCase()))return ''
    const action=k===-2?'details('+i+')':k<0?'toggle('+i+')':'place('+k+','+i+')'
    return '<button type="button" id="row'+i+'" class="row" '+(k===-1?'aria-pressed="'+pinned+'"':'')+' style="--ink:'+color+'" onclick="'+action+'">'+icon(i)+'<span>'+safe(name)+'</span>'+money(i)+'<em>'+(k===-1?(pinned?'★':'☆'):'›')+'</em></button>'
  }).join('')||'<p>Конвертов не найдено</p>'
}
function place(k,i){
  if(slots[k]!==null||slots.includes(i)){
    warning.textContent='Выбор изменился. Открой список заново.'
    return
  }
  slots[k]=i
  modal.close()
  render()
  grid.children[k].firstElementChild.focus()
}
function createAt(k){
  show('Создать конверт','<small>Фрагмент формы создания</small><label class="field">Название<div class="control"><input required maxlength="60" id="newName" placeholder="Название конверта"></div></label><label class="choice"><span>В избранное<small id="statusText">На Главной · место '+(k+1)+'</small></span><input id="pin" type="checkbox" role="switch" checked></label>',
  '<button class="btn btn-secondary" type="button" onclick="modal.close()">Отмена</button><button class="btn">Создать</button>')
  pin.onchange=()=>statusText.textContent=pin.checked?'На Главной · место '+(k+1):'Без добавления на Главную'
  modal.querySelector('form').onsubmit=e=>{
    e.preventDefault()
    if(!newName.value.trim())return
    if(pin.checked&&slots[k]!==null){warning.textContent='Место уже занято.';return}
    const i=data.push([newName.value.trim(),0,'#008779','M2 5H22V19H2ZM2 5L12 13L22 5'])-1
    if(pin.checked)place(k,i)
    else{modal.close();render()}
  }
}
function details(i){
  show(data[i][0],'<div class="row">'+icon(i)+'<span>Остаток</span>'+money(i)+'</div><p>История операций</p><small>В приложении здесь откроется существующая карточка конверта с историей и действиями.</small>')
}
reset(5)
