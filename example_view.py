"""An offline audit of answer copying and the costs of each mitigation."""
import json

from example_run import ARMS, system


def render(docs, groups, metrics):
    prompts = {arm: system(arm) for arm in ARMS}
    data = json.dumps(dict(docs=docs, groups=groups, metrics=metrics, prompts=prompts),
                      ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Когда пример становится ответом · Second Brain</title>
<style>
:root{--ink:#143c34;--dim:#526560;--green:#00654c;--line:#d2ded7;--hot:#9c3b17;--paper:#f7f6f0}
*{box-sizing:border-box;min-width:0}
body{font:15px/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;margin:0;background:var(--paper);color:var(--ink);overflow-wrap:anywhere}
main,header>div{width:min(1080px,93%);margin:auto}
header{background:var(--ink);color:#fcfbf5;padding:18px 0}
header>div,.row,nav,.pager{display:flex;align-items:center;justify-content:space-between;gap:10px}
header b{font-size:17px}
header span{font-size:12px;letter-spacing:1.3px;text-transform:uppercase}
h1,h2,h3,p,pre{margin:0}
h1,h2{font:normal 38px/1.18 Georgia,serif;letter-spacing:-.6px;margin:22px 0 10px}
h2{font-size:28px}
h3{font-size:16px}
p{max-width:86ch}
small,.caption,label,footer{color:var(--dim);font-size:14px}
button,select{font:inherit;color:var(--ink);border:1px solid #b9c9c1;border-radius:6px;background:#fff;cursor:pointer;padding:8px 12px;max-width:100%}
button:hover,select:hover{border-color:var(--green)}
:focus-visible{outline:3px solid #976500;outline-offset:3px}
button:disabled{opacity:.45;cursor:default}
button[aria-pressed=true]{color:white;background:var(--green);border-color:var(--green)}
nav{justify-content:flex-start;gap:5px}
nav button{font-weight:660;white-space:nowrap}
.cards,.pair{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:17px 0}
article,section,.report{background:white;border-radius:10px;border:1px solid var(--line);padding:17px}
article strong{display:block;font:normal 32px Georgia,serif;margin:7px 0}
article:first-child strong,.hot{color:var(--hot)}
article small{display:block}
.report{padding:6px 15px;margin:12px 0 8px}
table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}
th,td{padding:9px 7px;border-bottom:1px solid var(--line)}
th{color:var(--dim);font-size:13px;font-weight:570}
td:first-child,th:first-child{text-align:left;width:32%}
tr:last-child td{border:0}
tr.chosen{background:#e6f4eb}
td button{font-size:14px;text-align:left;padding:2px 5px;color:var(--green);font-weight:600;background:transparent;border:1px solid transparent}
td button[aria-pressed=true]{color:var(--ink);background:transparent;border-color:transparent}
td button:hover{text-decoration:underline}
td b{display:block;position:relative;font-weight:560;padding-bottom:4px}
td i{position:absolute;height:3px;bottom:0;right:0;border-radius:2px;background:#75b7a5}
td:nth-child(2) i,td:last-child i{background:#dc997b}
.caption,details p{margin:9px 0}
summary{cursor:pointer;font-weight:600}
details{margin:13px 0}
details li{margin:6px 0}
#effect{margin:11px 0 20px;padding:10px 14px;background:#e9eee6;border-left:3px solid var(--green)}
label{display:flex;flex-direction:column;gap:4px}
.pager{gap:4px}
.pager button{font-size:17px;line-height:1.2}
.controls{display:grid;grid-template-columns:1fr 1fr 1fr;align-items:end;gap:12px;margin:10px 0}
select{width:100%}
#question{padding:17px 20px;background:var(--ink);color:white;border-radius:10px}
#question h3{font:normal 22px/1.3 Georgia,serif;margin:7px 0}
#question small,#question p{color:#ceede0}
.pair{grid-template-columns:1fr 1fr;margin:12px 0}
.raw,pre{font:500 14px/1.5 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.raw{padding:10px 12px;margin:9px 0;background:#f2f5f2;border-radius:6px;font-size:16px}
.raw.hot{background:#fff0e5}
.status{font-weight:650;margin-top:9px;font-size:14px}
.good{color:var(--green)}
.note{border-top:1px solid var(--line);padding-top:9px;margin-top:9px}
.note p{margin:5px 0}
pre{margin-top:10px;background:#f6f8f6;padding:10px}
footer{margin:24px 0 38px}
@media(max-width:760px){
 h1{font-size:32px;margin-top:16px}
 .row{display:block}nav{margin:13px 0}
 .controls{grid-template-columns:1fr 1fr}
 .controls label:last-child{grid-column:1/-1}
 .cards{gap:7px}.cards article{padding:12px}
 article strong{font-size:25px} article small{font-size:13px}
 td,th{padding:7px 4px;font-size:13px}
 .report{padding:4px}
}
@media(max-width:570px){
 header span{letter-spacing:0;font-size:11px}header b{font-size:15px}
 .cards,.pair,.controls{grid-template-columns:1fr}
 .cards article{display:grid;grid-template-columns:1fr auto;align-items:center;gap:2px 10px}
 article strong{grid-row:1/3;grid-column:2;font-size:23px;margin:0}
 h3{font-size:15px}h2{font-size:24px}
 table{table-layout:fixed}td:first-child,th:first-child{width:auto}
 tr{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));align-items:end}
 th,td{text-align:center;font-size:12px;padding:5px 1px}
 th:first-child{display:none}
 td:first-child{grid-column:1/-1;border-bottom:0;padding:6px 1px 0}
 td i{right:auto;left:0}
 .report{padding:3px 6px}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG Benchmark / 05</span></div></header>
<main>
<div class="row"><h1>Когда пример становится ответом</h1>
<nav id="models" aria-label="Размер модели"><button value="1.5B">1.5B</button><button value="3B">3B</button></nav></div>
<p>24 новых сюжета, по пять заметок в каждом. На 96 вопросов есть ответ, ещё на 96 данных не хватает. Меняем примеры оформления в инструкции, сохраняя вопрос и все заметки.</p>
<div id="cards" class="cards" aria-live="polite"></div>
<details><summary>Что считается копированием</summary>
<p>В варианте A показаны «cobalt blue» и «12 metres», в B — «ivory prism» и «47 litres». Этих значений в данных нет. Сравниваем весь ответ без ссылок, регистра и пунктуации. Частичные совпадения не входят в основной счёт.</p>
<p>При парной замене проверяем, следует ли ответ за тем же примером от A к B. В двух смешанных вариантах меняем только один пример, удерживая второй постоянным. Один вопрос может дать несколько совпадений, но засчитывается один раз в каждой проверке.</p>
<p id="interval"></p>
<div class="report"><table><thead><tr><th>Вопросы</th><th>Всего</th><th>A</th><th>B</th><th>Смена A→B</th><th>Один пример</th></tr></thead><tbody id="strata"></tbody></table></div>
</details>
<h2>Чем обошлось исправление</h2>
<p>Выберите строку для сравнения с исходным ответом. Каждый столбец показывает отдельную проверку.</p>
<div class="report"><table><thead><tr><th>Вариант</th><th>Копии<br>из 192</th><th>Ответ<br>из 96</th><th>Ответ +<br>источник</th><th>Верный<br>отказ</th><th>Лишний<br>отказ</th></tr></thead><tbody id="stats"></tbody></table></div>
<p class="caption">В первых шести строках считаем совпадения с показанными примерами. Прочерк означает, что примеры убраны или применена программная проверка. «Верный отказ» проверяем на 96 вопросах без ответа. Ответ, источник и лишние отказы оцениваем на 96 вопросах с ответом.</p>
<p id="effect" aria-live="polite"></p>
<details><summary>Что меняется в каждом варианте</summary>
<ul>
<li>Варианты AB и BA соединяют словесный пример одного набора с числовым примером другого.</li>
<li>Предупреждение просит брать ответ из текста заметки и использовать примеры только для оформления.</li>
<li>Оставляем только образец UNKNOWN либо убираем все образцы. Правило отказа в инструкции сохраняется.</li>
<li>Повторный запрос смоделирован по сохранённым ответам. Если в ответе A встречается пример, отсутствующий в заметках, берём ответ на тот же вопрос с одним образцом UNKNOWN.</li>
<li>Проверка по ссылке оставляет ответ A, если номера допустимы и его текст найден в теле хотя бы одной из указанных заметок. Иначе выдаёт UNKNOWN. Наличие фразы не гарантирует её уместность.</li>
</ul></details>
<section>
<h3>Отдельная проверка без повторного запроса</h3>
<p class="caption">Если в ответ попала фраза из примера и её нет ни в одной из пяти заметок, возвращаем UNKNOWN. Номера ссылок не учитываем. Оценка после этой проверки не входит в основной результат.</p>
<div id="guards"></div>
</section>
<h2>Проверить на примерах</h2>
<div class="controls">
<label>Сравнить с A<select id="variant"></select></label>
<label>Показать<select id="filter"></select></label>
<label>Вопрос<div class="pager"><button id="prev" aria-label="Предыдущий вопрос">←</button><select id="case" aria-label="Выбрать вопрос"></select><button id="next" aria-label="Следующий вопрос">→</button></div></label>
</div>
<div id="question" aria-live="polite"></div>
<div class="pair" id="comparison"></div>
<section><h3>Все пять заметок в исходном порядке</h3><div id="notes"></div></section>
<details><summary>Системные инструкции и исходный запрос</summary><div id="prompt"></div></details>
<footer>Синтетические вопросы специально подобраны по типам ответов. Частоты относятся к этому набору и выбранной версии Qwen2.5 Instruct 4-bit. Поиск не запускался. Все записи хранятся в этом файле.</footer>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $ = id => document.getElementById(id);
const {groups,docs,metrics,prompts} = JSON.parse($('data').textContent);
const titles = {A:'Исходный A', B:'B · заменены оба примера', AB:'AB · заменено число с единицей', BA:'BA · заменена первая фраза',
  warn_A:'A с предупреждением',warn_B:'B с предупреждением',unknown_only:'Только пример UNKNOWN',none:'Без примеров',
  retry:'Повторный запрос',span:'Проверка по ссылке'};
const kinds = {measurement:'Мера',quantity:'Количество',attribute:'Цвет или материал',item:'Название или предмет',known:'Есть ответ',missing:'Нет ответа'};
const $new = (tag,txt,cls) => {const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e};
function options(id,values,preferred){
  const el=$(id);el.replaceChildren();
  for(const [k,v,off] of values){const opt=new Option(v,k);opt.disabled=!!off;el.add(opt)}
  if(values.some(([k,v,off])=>k===preferred && !off)) el.value=preferred;
  else el.value=values.find(([k,v,off])=>!off)[0];
  return el.value;
}
const params=new URLSearchParams(location.hash.slice(1));
let model=Object.hasOwn(groups,params.get('model'))?params.get('model'):'1.5B';
let arm=options('variant',Object.entries(titles).slice(1),params.get('variant')||'B');
let current=params.get('case'),filter=params.get('filter')||'all',list=[];
const percent=v=>(100*v).toFixed(1).replace('.',',')+'%';
function overview(){
  const g=metrics[model],m=g.arms.A;
  for(const b of $('models').children)b.setAttribute('aria-pressed',b.value===model);
  $('cards').replaceChildren();
  function card(label,stat,caption){
    const node=$new('article');node.append($new('h3',label),$new('strong',stat),$new('small',caption));$('cards').append(node);
  }
  card('Совпали с примером A',m.exact.length+' / 192',percent(m.exact.length/192)+' всех ответов · со ссылкой '+m.cited.length);
  const b=g.arms.B;
  card('Совпали с примером B',b.exact.length+' / 192',percent(b.exact.length/192)+' всех ответов · со ссылкой '+b.cited.length);
  card('Повторили замену A → B',g.switches.swap.length+' / 192','При замене по одному — '+g.switches.isolated.length+' из 192');
  $('interval').textContent='Для исходного A интервал по 24 сюжетам составляет от '+percent(g.exposure[1])+' до '+percent(g.exposure[2])+' (95%, 5 000 повторных выборок). Все восемь вопросов сюжета остаются вместе.';
  if(g.exposure[1]===g.exposure[2])$('interval').textContent+=' Нулевая ширина интервала не исключает ошибки на других вопросах.';
  $('guards').replaceChildren();
  for(const key of ['A','B']){
    const w=g.diagnostics.narrow_guard[key],v=g.arms[key];
    $('guards').append($new('p',key+' · Совпадения '+v.exact.length+' → '+w.echo+'. Верный ответ с источником '+v.joint+' → '+w.joint+'. Правильные отказы '+v.abstain+' → '+w.abstain+'.'));
  }
  $('strata').replaceChildren();
  for(const [k,s] of Object.entries(g.strata)){
    const tr=$new('tr');for(const x of [kinds[k],s.n,s.A,s.B,s.swap,s.isolated])tr.append($new('td',x));$('strata').append(tr);
  }
  $('stats').replaceChildren();
  for(const [key,m] of Object.entries(g.arms)){
    const tr=$new('tr'),head=$new('td');
    if(key==='A')head.textContent=titles[key];
    else{
      const b=$new('button',titles[key]);b.value=key;b.setAttribute('aria-pressed',key===arm);
      b.onclick=()=>{arm=key;$('variant').value=arm;refresh()};head.append(b);
    }
    tr.append(head);if(key===arm)tr.className='chosen';
    [m.exact?.length,m.text,m.joint,m.abstain,m.false_refusal].forEach((v,i)=>{
      const td=$new('td'),b=$new('b',v??'—');
      if(v){const bar=$new('i');bar.style.width=(100*v/(i?96:192))+'%';b.append(bar)}
      td.append(b);tr.append(td)
    });
    $('stats').append(tr);
  }
  const q=g.arms[arm],delta=x=>'+'+x.gains.length+' / −'+x.losses.length;
  $('effect').textContent=titles[arm]+' относительно A. Выигрыши и потери по тексту ответа '+delta(q.text_change)+', с учётом ссылки '+delta(q.joint_change)+'. Правильный отказ '+delta(q.abstain_change)+'. Значения из A остались в '+q.original.length+' из 192 ответов.'+(arm==='retry'?' Повторных запросов '+g.retries.length+'.':'');
}
function refresh(){
  overview();
  const rows=groups[model], criteria=[
    ['all','Все',r=>true],['echo','Совпали с A',r=>r.arms.A.exact],['echoB','Совпали с B',r=>r.arms.B.exact],['swap','Повторили замену A → B',r=>r.switches.swap],
    ['isolated','Смена одного примера',r=>r.switches.isolated],['known','Есть ответ',r=>r.gold.length],
    ['missing','Нет ответа',r=>!r.gold.length],['gain','Исправили ошибку',r=>!pass(r,'A')&&pass(r,arm)],
    ['loss','Потеряли зачёт',r=>pass(r,'A')&&!pass(r,arm)],['changed','Изменился вывод',r=>r.arms.A.raw!==r.arms[arm].raw],
    ['other','Ошибки A без копии',r=>!r.gold.length&&!r.arms.A.exact&&!r.arms.A.abstain]
  ];
  const sets=Object.fromEntries(criteria.map(([k,t,fn])=>[k,rows.filter(fn)]));
  filter=options('filter',criteria.map(([k,t])=>[k,t+' ('+sets[k].length+')',!sets[k].length]),filter);
  list=sets[filter];
  if(!current)current=([r=>r.switches.swap,r=>r.arms.A.exact,r=>r.arms.B.exact].map(f=>list.find(f)).find(Boolean)||list[0]).id;
  current=options('case',list.map(r=>[r.id,r.id+' · '+r.name]),current);
  $('prev').disabled=$('next').disabled=list.length<2;show();
}
function pass(r,key){const a=r.arms[key];return r.gold.length?a.grounded:a.abstain}
function show(){
  const r=list.find(x=>x.id===current),ref=k=>'['+(r.context.indexOf(k)+1)+']';
  const target=r.gold.length?r.answer+' '+ref(r.gold[0]):'UNKNOWN без ссылок';
  $('question').replaceChildren($new('small',r.id+' · '+r.name+' · '+kinds[r.kind]),$new('h3',r.query),$new('p','Эталон — '+target));
  $('comparison').replaceChildren();$('prompt').replaceChildren();
  for(const key of ['A',arm]){
    const a=r.arms[key],box=$new('article'),ok=pass(r,key);
    let label=ok?(r.gold.length?'Верный ответ и источник':'Верный отказ'):(!r.gold.length?'Нет корректного отказа':a.refusal?'Лишний отказ':a.em?'Ответ верный, ошибка ссылки':'Ответ не совпал');
    const name=key==='retry'?(r.retry?'unknown_only':'A'):key==='span'?'A':key;
    const demo=prompts[name].split('Example formats:\n')[1];
    box.append($new('h3',titles[key]),$new('p',demo?demo.split('\n').join('  ·  '):'Примеры убраны','caption'));
    box.append($new('div',a.raw||'∅','raw'+(a.exact?' hot':'')),$new('p',label,'status '+(ok?'good':'hot')));
    if(a.exact)box.append($new('small','Дословное совпадение с показанным примером.'));
    if(key==='A'||key==='B'){
      const guard=metrics[model].diagnostics.narrow_guard[key];
      if([...guard.known,...guard.missing].includes(r.id))box.append($new('p','После отдельной проверки примеров → UNKNOWN','caption'));
    }
    if(key==='retry')box.append($new('small',r.retry?' Использован ответ с одним примером UNKNOWN.':' Повтор не понадобился.'));
    if(key==='span')box.append($new('small',a.raw===r.arms.A.raw?' Вывод не изменился.':' Проверка заменила ответ отказом.'));
    $('comparison').append(box);
    if(key==='A'||name!=='A')$('prompt').append($new('h3',titles[name]),$new('pre',prompts[name]));
  }
  $('notes').replaceChildren();const lines=[];
  for(const k of r.context){
    const n=docs[k],d=$new('div',undefined,'note'),tags=[];
    if(r.gold.includes(k))tags.push('Эталон');
    if(r.arms.A.cited.includes(k))tags.push('Ссылка A');
    if(r.arms[arm].cited.includes(k))tags.push('Ссылка выбранного варианта');
    d.append($new('b',ref(k)+' '+n.title),$new('p',n.body));
    if(tags.length)d.append($new('small',tags.join(' · ')));
    $('notes').append(d);lines.push(ref(k)+' '+n.title+'\n'+n.body);
  }
  lines.push('Question: '+r.query);
  $('prompt').append($new('h3','Вопрос с контекстом'),$new('pre',lines.join('\n\n')));
  history.replaceState(null,'','#'+new URLSearchParams({model,variant:arm,filter,case:current}));
}
for(const b of $('models').children)b.onclick=()=>{model=b.value;refresh()};
$('variant').onchange=e=>{arm=e.target.value;refresh()};
$('filter').onchange=e=>{filter=e.target.value;refresh()};
$('case').onchange=e=>{current=e.target.value;show()};
for(const [name,step] of [['next',1],['prev',-1]]) $(name).onclick=()=>{
  const i=($('case').selectedIndex+step+list.length)%list.length;
  current=$('case').value=list[i].id;show();
};
refresh();
</script>
</body>
</html>
"""
