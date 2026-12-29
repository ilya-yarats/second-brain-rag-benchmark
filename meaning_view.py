"""Render paired wording tests as a single offline page."""
import json


METHODS = ('lexical', 'direct1', 'parts1', 'direct3', 'parts3')
EXPECTED = {'conflict': 'conflict', 'support': 'support', 'agree': 'support',
            'wrong': 'wrong', 'missing': 'missing'}
WORDINGS = ('plain', 'alias', 'rewrite')
ORDERS = ('original', 'reverse')


def examples(rows):
    seen = set()
    result = []
    for row in rows:
        key = tuple(row[k] for k in ('id', 'variant', 'wording', 'order'))
        if key in seen:
            raise ValueError('Duplicate case')
        seen.add(key)
        if row['wording'] not in WORDINGS or row['order'] not in ORDERS:
            raise ValueError('Unexpected wording or order')
        if row['variant'] not in EXPECTED or row['expected'] != EXPECTED[row['variant']]:
            raise ValueError('Unexpected reference')
        item = {k: row[k] for k in ('id', 'variant', 'wording', 'order', 'query', 'link',
                                    'text', 'facts', 'expected')}
        item['decisions'] = {method: row['decisions'][method] for method in METHODS}
        if any(d not in (*EXPECTED.values(), 'invalid') for d in item['decisions'].values()):
            raise ValueError('Unexpected verdict')
        item['raw'] = {}
        for model in ('1.5B', '3B'):
            raw = row['raw'][model]
            if len(raw['parts']) != 2 or len(row['facts']) != 2:
                raise ValueError('Expected two reports and two applicability replies')
            item['raw'][model] = dict(direct=raw['direct'], parts=raw['parts'])
        if 'diagnostic' in row:
            item['diagnostic'] = {k: row['diagnostic'][k] for k in
                                  ('threshold', 'values', 'choices', 'decision')}
        result.append(item)
    if not result:
        raise ValueError('Empty sample')
    return result


def render(rows):
    data = json.dumps(examples(rows), ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Способы распознать противоречие · Second Brain</title>
<style>
:root{--ink:#143a34;--soft:#485f58;--paper:#f8f7f1;--line:#d6dfd8;--green:#006852;--rust:#973c1c}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--paper);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;color:var(--ink);overflow-wrap:anywhere}
header{background:var(--ink);color:white;padding:13px 0}
main,header>div{width:min(1100px,94%);margin:auto}
header>div,.bar,nav,label{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
nav,label{justify-content:flex-start}
header b{font-size:17px}
header span,.kicker{font-size:12px;letter-spacing:1px}
h1,h2,h3,p{margin:0}
h1,h2,.quote{font:normal 34px/1.17 Georgia,serif;letter-spacing:-.25px}
h1{margin:18px 0 8px}
h2{font-size:22px;line-height:1.27}
h3{font-size:16px;margin:0 0 8px}
.bar{margin:18px 0 10px}
button,select{background:white;color:var(--ink);font:inherit;font-size:14px;border:1px solid #a8bdb5;border-radius:7px;padding:7px 10px;min-height:36px;cursor:pointer;max-width:100%}
button:hover,select:hover{border-color:var(--green)}
button:disabled{opacity:.45;cursor:default}
:focus-visible{outline:3px solid #916309;outline-offset:3px}
[hidden]{display:none!important}
table{width:100%;border-collapse:collapse;background:white;font-variant-numeric:tabular-nums;text-align:right}
th,td{border-bottom:1px solid var(--line);padding:7px 10px}
th:first-child,td:first-child{text-align:left}
thead th,small,.note,footer,label{font-size:14px;color:var(--soft)}
thead th{font-weight:500}
tbody th{font-weight:550}
#totals{margin:14px 0 8px}
#totals td{white-space:nowrap}
#totals th:last-child,#totals td:last-child{background:#e0efe6}
#totals button{font:inherit;font-variant-numeric:tabular-nums;background:none;color:var(--green);border:0;padding:0 3px;min-height:25px;text-decoration:underline;text-decoration-color:#89b7ab;text-underline-offset:3px}
#totals td:nth-child(5) button{color:var(--rust);text-decoration-color:#d0a28f}
#totals button:hover{color:var(--ink);text-decoration-color:currentColor}
.note{margin-top:8px}
#case{font:600 15px ui-monospace,Menlo,monospace}
#question{background:var(--ink);color:white;border-radius:10px;padding:14px 18px;margin-bottom:12px}
#question .kicker,#question small{color:#c2e6d9}
#question h2{margin:6px 0}
#question b{font-size:16px;margin-left:5px}
#proposal{color:#ffe5ae}
#answers{display:flex;gap:6px 28px;flex-wrap:wrap;margin-top:7px}
.duo{display:grid;grid-template-columns:1fr 1.15fr;gap:12px;align-items:start}
.panel{border:1px solid var(--line);background:white;border-radius:10px;padding:14px}
.quote{font-size:17px;line-height:1.36;letter-spacing:0;margin-top:4px}
#versions{display:grid;gap:6px}
#versions button{padding:9px 11px;text-align:left;background:#fafbf9;width:100%;border-color:var(--line)}
#versions small{font-size:13px;font-weight:600;display:block}
#versions .quote{display:block}
#versions [aria-pressed=true]{background:#edf7ef;border-color:var(--green);box-shadow:inset 3px 0 var(--green)}
#versions [aria-pressed=true] small{color:var(--green)}
#versions button:hover{border-color:var(--green)}
mark{background:#ffebb7;color:inherit}
#compare{margin-top:9px}
#cross{margin-top:5px}
.fixed{margin:6px 0 10px;padding:4px 11px}
.fixed small{font-size:13px}
.matrix th,.matrix td{font-size:14px;padding:10px 3px}
.tag{overflow-wrap:normal;font-weight:600;border-radius:5px;padding:3px 6px;display:inline-block;font-size:13px}
.good{color:#005543;background:#e3f2e9}
.bad{color:var(--rust);background:#ffece5}
.warn{color:#765109;background:#fff1ca}
summary{font-weight:550;cursor:pointer;font-size:14px}
details{margin:12px 0 4px}
pre{font:13px/1.5 ui-monospace,Menlo,monospace;background:#f5f5f0;white-space:pre-wrap;padding:8px;margin:5px 0}
footer{border-top:1px solid var(--line);padding:14px 0 28px;margin-top:18px}
@media(max-width:980px){
  .duo{grid-template-columns:1fr}
  h1{font-size:29px}
  th,td{padding:7px 5px}
}
@media(max-width:760px){
  h1{font-size:26px}
  h2{font-size:20px}
  #totals tr{display:grid;grid-template-columns:repeat(5,1fr)}
  #totals th,#totals td{padding:6px 0;text-align:center;font-size:13px;white-space:normal}
  #totals thead th{font-size:12px}
  #totals th:first-child{grid-column:1/-1;text-align:left;padding:8px 6px 0;border:0;font-size:14px}
  #totals thead th:first-child{display:none}
  .panel,#question{padding:11px}
  .bar{gap:7px}
  button,select{font-size:13px;padding:6px 8px}
  .matrix th:first-child{width:26%}
  .matrix td,.matrix th{font-size:13px;padding:7px 2px}
  .tag{font-size:12px;padding:3px 5px}
  header span{font-size:11px}
  .quote{font-size:16px}
}
@media(max-width:520px){
  .matrix tr{display:grid;grid-template-columns:1fr .95fr 1fr}
  .matrix tr th:first-child{grid-column:1/-1;border:0;width:auto;padding:6px 0 0}
  .matrix thead th:first-child{display:none}
  .matrix td,.matrix thead th{text-align:center;font-size:12px;padding:6px 1px}
  #totals thead th{font-size:11px}
  #totals button{padding:0}
  .matrix .tag{font-size:clamp(10px,3vw,12px);padding:2px 2px}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 12</span></div></header>
<main>
<h1>Удаётся ли распознать конфликт после перефразирования?</h1>
<p>Когда две записи дают разные числа для одного условия, возникает противоречие.
Для разных условий оба значения могут быть верны. Проверяем оба случая на одних и тех же 16 вопросах.</p>
<table id="totals" aria-label="Распознавание конфликта и проверка на ложные тревоги">
  <thead><tr><th>Проверка</th><th>Исходный текст</th><th>Синоним</th><th>Новая фраза</th><th>Ложная тревога</th><th>Оба случая</th></tr></thead>
  <tbody id="counts"></tbody>
</table>
<p class="note">Первые три оценки показывают, сколько конфликтов проверка распознала при обоих порядках записей.
Для новой фразы добавили похожий пример с разными условиями. Если проверка хоть раз нашла в нём конфликт, это ложная тревога.
В последнем столбце засчитываем только вопросы, где проверка верно решила обе задачи в обоих порядках.</p>
<p class="note">Нажмите на число, чтобы открыть пример. Повторное нажатие покажет следующий.</p>
<div class="bar">
  <h2>Разбор примера</h2>
  <nav aria-label="Вопросы">
    <button id="prev" aria-label="Предыдущий вопрос">←</button>
    <label>Вопрос <select id="case"></select></label>
    <button id="next" aria-label="Следующий вопрос">→</button>
    <label>Ситуация <select id="variant"></select></label>
    <label>Порядок <select id="order"></select></label>
  </nav>
</div>
<section aria-live="polite">
  <div id="question">
    <span class="kicker" id="caption"></span>
    <h2 lang="en" id="query"></h2>
    <p lang="en" id="link"></p>
    <div id="answers">
      <span><small>Предложенный ответ</small> <b lang="en" id="proposal"></b></span>
      <span><small>Эталон</small> <b id="gold"></b></span>
    </div>
  </div>
  <div class="duo">
    <section class="panel">
      <h3>Сравните три формулировки</h3>
      <div id="evidence">
        <div class="fixed" id="fixed"><small id="same"></small><p class="quote" id="constant" lang="en"></p></div>
        <div id="versions" role="group" aria-label="Формулировка"></div>
      </div>
      <p class="note">Жёлтым выделены заменённые слова. Выберите фразу, чтобы увидеть решения для неё.</p>
    </section>
    <section class="panel">
      <h3 id="heading"></h3>
      <table class="matrix" id="results" aria-label="Решения по выбранному примеру">
        <thead><tr><th>Проверка</th><th>Решение</th><th>Подходят записи</th><th>При перестановке</th></tr></thead>
        <tbody id="methods"></tbody>
      </table>
      <p class="note" id="explain"></p>
      <button id="compare" type="button"></button>
      <details>
        <summary>Решения для всех трёх формулировок</summary>
        <p class="note" id="crossorder"></p>
        <table class="matrix" id="cross" aria-label="Решения для каждого текста">
          <thead><tr><th>Проверка</th><th>Исходный текст</th><th>Синоним</th><th>Новая фраза</th></tr></thead>
          <tbody id="compareRows"></tbody>
        </table>
      </details>
      <details>
        <summary>Исходные ответы моделей</summary>
        <p class="note">S — ответ подтверждён, W — другое значение, C — конфликт, M — нет данных.
          В проверке по отдельности Y означает, что запись подходит к условию, N — что не подходит.</p>
        <div id="raw"></div>
      </details>
    </section>
  </div>
</section>
<section id="diagnostic" class="panel" style="margin-top:14px" hidden>
  <h3>Дополнительная проверка 3B · другой порог для ответа «да»</h3>
  <p id="adjustedTotals"></p>
  <p class="note">Порог для выбранного вопроса рассчитан только на исходных текстах остальных 15 вопросов.
    Чем выше оценка, тем больше модель склоняется к «да». Это разность оценок Y и N до выбора буквы, а не вероятность.</p>
  <p class="note" id="threshold"></p>
  <p style="margin-top:6px"><b>Решение с новым порогом</b> <span id="adjusted"></span></p>
</section>
<details open>
  <summary>Как читать результаты</summary>
  <p class="note">При прямой проверке модель видит сразу обе записи и выносит решение.
    При раздельной проверке модель видит по одной записи со скрытым числом и определяет, относится ли запись к вопросу.
    Затем программа сравнивает числовые значения. В таблице видны номера записей, которые модель сочла подходящими.</p>
  <p class="note">Зелёным отмечено совпадение с эталоном, красным — ошибка. В каждом примере сравниваем одну величину в одинаковых единицах.
    Формулировки и порядок меняются, факты в рамках каждой ситуации остаются прежними.</p>
</details>
<footer>Синтетические примеры на английском · Qwen2.5 Instruct, 4-bit · Работает без сети.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),rows=JSON.parse($('data').textContent);
const names={lexical:'Сравнение слов',direct1:'1.5B · напрямую',parts1:'1.5B · раздельно',direct3:'3B · напрямую',parts3:'3B · раздельно'};
const verdict={support:'Подтверждено',wrong:'Другое значение',conflict:'Конфликт',missing:'Нет данных',invalid:'Сбой формата'};
const variants={conflict:'Конфликт',support:'Два разных условия',agree:'Обе записи согласны',wrong:'Чужое значение',missing:'Нет нужной записи'};
const wording={plain:'Исходный текст',alias:'Синоним',rewrite:'Новая фраза'};
const orders={original:'Исходный',reverse:'Обратный'};
const reasons={
  support:'Для нужного условия есть подтверждение. Другое значение относится к похожему случаю.',
  wrong:'Подходящая запись даёт другое значение.',
  conflict:'Записи дают разные значения для одного условия. Выбрать одно из них нельзя.',
  missing:'Ни одна запись не относится к нужному условию.',
  agree:'Для нужного условия обе записи дают одно и то же значение.'};
const ids=[...new Set(rows.map(r=>r.id))].sort();
let current;
function node(tag,text,css){
  const n=document.createElement(tag);
  if(text!==undefined)n.textContent=text;
  if(css)n.className=css;
  return n;
}
function summarize(){
  const group=(id,v,w)=>rows.filter(r=>r.id===id&&r.variant===v&&r.wording===w);
  const labels=[...$('totals').querySelectorAll('thead th')].slice(1).map(th=>th.textContent);
  for(const [m,name] of Object.entries(names)){
    const tr=node('tr');
    tr.dataset.method=m;
    tr.append(node('th',name));
    const matched=(id,v,w)=>{
      const g=group(id,v,w);
      return g.length===2&&g.every(r=>r.decisions[m]===r.expected);
    };
    const detected=(id,w)=>matched(id,'conflict',w);
    const alarm=id=>group(id,'support','rewrite').some(r=>r.decisions[m]==='conflict');
    const lists=Object.keys(wording).map(w=>ids.filter(id=>detected(id,w)));
    lists.push(ids.filter(alarm),lists[2].filter(id=>matched(id,'support','rewrite')));
    for(const [i,hits] of lists.entries()){
      const td=node('td'),text=hits.length+' / '+ids.length;
      if(!hits.length)td.textContent=text;
      else{
        const b=node('button',text);
        b.setAttribute('aria-label',[name,labels[i],text,'Показать пример'].join(' · '));
        b.onclick=()=>{
          const id=hits[(hits.indexOf(current.id)+1)%hits.length];
          const g=group(id,i===3?'support':'conflict',Object.keys(wording)[i]||'rewrite');
          choose(i===3?g.find(r=>r.decisions[m]==='conflict'):g[0]);
        };
        td.append(b);
      }
      tr.append(td);
    }
    $('counts').append(tr);
  }
}
function applicable(raw){
  const flags=raw.map(s=>s.trim());
  if(!flags.every(v=>['Y','N'].includes(v)))return 'Сбой формата';
  return ['Нет','1','2','1 и 2'][Number(flags[0]==='Y')+2*Number(flags[1]==='Y')];
}
function changes(group,index){
  const words=w=>group.find(row=>row.wording===w)?.facts[index].match(/[\w-]+/g)||[];
  const a=words('plain'),b=words('alias');
  if(!a.length||!b.length)return {};
  while(a.length&&b.length&&a[0]===b[0]){a.shift();b.shift()}
  while(a.length&&b.length&&a.at(-1)===b.at(-1)){a.pop();b.pop()}
  return {plain:a.join(' '),alias:b.join(' '),rewrite:b.join(' ')};
}
function quote(text,phrase){
  const span=node('span',text,'quote');
  span.lang='en';
  const start=phrase?text.indexOf(phrase):-1;
  if(start>=0&&start===text.lastIndexOf(phrase)){
    span.replaceChildren(text.slice(0,start),node('mark',phrase),text.slice(start+phrase.length));
  }
  return span;
}
function show(r,group){
  current=r;
  $('diagnostic').hidden=!r.diagnostic;
  if(r.diagnostic){
    const d=r.diagnostic;
    const selected=rows.filter(x=>x.wording===r.wording&&x.order==='original'&&x.diagnostic);
    const passed=ids.filter(id=>['support','conflict'].every(v=>selected.some(x=>
      x.id===id&&x.variant===v&&x.diagnostic.decision===x.expected)));
    const confirmed=selected.filter(x=>x.diagnostic.decision==='support');
    const retained=confirmed.filter(x=>x.expected==='support').length;
    $('adjustedTotals').textContent=wording[r.wording]+' · обе задачи решены для '+passed.length+
      ' из '+ids.length+' вопросов. Верных ответов сохранено '+retained+' из '+(ids.length*2)+
      ', ложных одобрений '+(confirmed.length-retained)+' из '+(ids.length*3)+'.';
    const fmt=n=>n.toFixed(3).replace('.',',');
    $('threshold').textContent='Для этого примера порог '+fmt(d.threshold)+'. '+
      d.values.map((val,n)=>'Запись '+(n+1)+' · '+fmt(val)+' ('+(d.choices[n]==='Y'?'подходит':'не подходит')+')').join('. ')+'.';
    $('adjusted').textContent=verdict[d.decision];
    $('adjusted').className=d.decision===r.expected?'tag good':'tag bad';
  }
  $('caption').textContent=r.id.toUpperCase()+' · '+variants[r.variant]+' · '+orders[r.order]+' порядок';
  $('query').textContent=r.query;
  $('proposal').textContent=r.text;
  $('link').textContent=r.link;
  $('gold').textContent=verdict[r.expected];
  $('heading').textContent='Решения · '+wording[r.wording].toLowerCase();
  $('explain').textContent=reasons[r.variant];
  const compare=$('compare');
  compare.hidden=!['support','conflict'].includes(r.variant);
  compare.textContent=r.variant==='conflict'?'Показать разные условия':'Показать конфликт';
  compare.onclick=()=>choose({...r,variant:r.variant==='conflict'?'support':'conflict'});
  const versions=$('versions');
  const constant=r.order==='original'?0:1;
  const changed=changes(group,1-constant);
  $('same').textContent='Запись '+(constant+1)+' · без изменений';
  $('constant').textContent=r.facts[constant];
  $('evidence').replaceChildren(...(constant===0?[$('fixed'),versions]:[versions,$('fixed')]));
  const focused=versions.contains(document.activeElement);
  versions.replaceChildren();
  for(const w of Object.keys(wording)){
    const item=group.find(x=>x.wording===w);
    if(!item)continue;
    const b=node('button');
    b.value=w;
    b.setAttribute('aria-pressed',r.wording===w);
    b.append(node('small','Запись '+(2-constant)+' · '+wording[w]),quote(item.facts[1-constant],changed[w]));
    b.onclick=()=>choose(item);
    versions.append(b);
  }
  if(focused)versions.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  const other=rows.find(x=>x.id===r.id&&x.variant===r.variant&&x.wording===r.wording&&x.order!==r.order);
  $('methods').replaceChildren();
  $('crossorder').textContent=orders[r.order]+' порядок записей.';
  $('compareRows').replaceChildren();
  $('raw').replaceChildren();
  for(const [m,name] of Object.entries(names)){
    const tr=node('tr');
    tr.dataset.method=m;
    const cell=row=>{
      const td=node('td');
      if(!row)td.textContent='—';
      else{
        const v=row.decisions[m],pass=v===row.expected;
        const badge=node('span',verdict[v],pass?'tag good':'tag bad');
        badge.title=pass?'Совпало с эталоном':'Не совпало с эталоном';
        td.append(badge);
      }
      return td;
    };
    const yes=m.startsWith('parts')?applicable(r.raw[m==='parts1'?'1.5B':'3B'].parts):'—';
    tr.append(node('th',name),cell(r),node('td',yes),cell(other));
    $('methods').append(tr);
    const cross=node('tr');
    cross.append(node('th',name),...Object.keys(wording).map(w=>cell(group.find(x=>x.wording===w))));
    $('compareRows').append(cross);
  }
  for(const [size,d] of Object.entries(r.raw)){
    $('raw').append(node('small',size+' · Прямой ответ и две проверки по отдельности'),
                  node('pre',[d.direct,...d.parts].map(x=>x||'∅').join(' · ')));
  }
  const params={case:r.id,variant:r.variant,wording:r.wording,order:r.order};
  history.replaceState(null,'','#'+new URLSearchParams(params));
}
function choose(values){
  const id=values.id||values.case;
  for(const [key,opts,labels] of [['case',ids,null],['variant',Object.keys(variants),variants],['order',Object.keys(orders),orders]]){
    const value=key==='case'?id:values[key];
    $(key).replaceChildren(...opts.map(v=>new Option(labels?labels[v]:v,v,false,v===value)));
    $(key).onchange=()=>choose({id:$('case').value,variant:$('variant').value,order:$('order').value,wording:current.wording});
  }
  const group=rows.filter(x=>x.id===$('case').value&&x.variant===$('variant').value&&x.order===$('order').value);
  show(group.find(x=>x.wording===values.wording)||group[0],group);
}
for(const d of [1,-1]){
  $(d===1?'next':'prev').onclick=()=>choose({...current,id:ids[(ids.indexOf(current.id)+d+ids.length)%ids.length]});
}
function openCase(){
  const params=Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  choose({case:ids[0],variant:'conflict',wording:'rewrite',order:'original',...params});
}
summarize();
addEventListener('hashchange',openCase);
openCase();
</script>
</body>
</html>
"""
