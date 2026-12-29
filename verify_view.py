"""Render the evidence checks and observed decisions as one self-contained page."""
import json


METHODS = ('span', 'lexical', '1.5B', '3B')
LABELS = ('support', 'wrong', 'conflict', 'missing')


def examples(rows):
    seen = set()
    result = []
    for r in rows:
        key = tuple(r[k] for k in ('scope', 'id', 'variant', 'expected', 'order'))
        if key in seen:
            raise ValueError('Duplicate verification case')
        seen.add(key)
        if r['scope'] not in ('replay', 'test') or r['order'] not in ('original', 'reverse'):
            raise ValueError('Unknown sample or statement order')
        item = {k: r[k] for k in ('scope', 'id', 'variant', 'expected', 'order', 'query',
                                  'text', 'link', 'facts')}
        if len(item['facts']) != 2 or item['expected'] not in LABELS:
            raise ValueError('Expected a pair of statements and a known label')
        item['decisions'] = {m: r['decisions'][m] for m in METHODS}
        if any(v not in (*LABELS, 'invalid') for v in item['decisions'].values()):
            raise ValueError('Unknown verdict')
        if 'overlap' in r:
            if len(r['overlap']) != 2:
                raise ValueError('Expected two sets of shared words')
            item['overlap'] = r['overlap']
        item['raw'] = {m: r['raw'][m] for m in METHODS[-2:]}
        result.append(item)
    if not result:
        raise ValueError('Missing verification cases')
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
<title>Проверка источников · Second Brain</title>
<style>
:root{--ink:#143a34;--soft:#485f58;--paper:#f8f7f1;--line:#d6dfd8;--green:#006852;--rust:#973c1c}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--paper);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;color:var(--ink);overflow-wrap:anywhere}
header{background:var(--ink);color:white;padding:13px 0}
main,header>div{width:min(1080px,94%);margin:auto}
header>div,.bar,nav,label{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
nav,label{justify-content:flex-start}
header b{font-size:17px}
header span,.kicker{font-size:12px;letter-spacing:1px}
h1,h2,p{margin:0}
h1,h2,.quote{font:normal 34px/1.19 Georgia,serif;letter-spacing:-.25px}
h1{margin:18px 0 8px}
h2{font-size:22px;line-height:1.27}
.bar{margin:16px 0 9px}
button,select{background:white;color:var(--ink);font:inherit;font-size:14px;border:1px solid #a8bdb5;border-radius:7px;padding:7px 10px;min-height:36px;cursor:pointer;max-width:100%}
button:hover,select:hover{border-color:var(--green)}
button[aria-pressed=true]{background:var(--green);border-color:var(--green);color:white}
button:disabled{opacity:.45;cursor:default}
:focus-visible{outline:3px solid #916309;outline-offset:3px}
[hidden]{display:none!important}
table{width:100%;border-collapse:collapse;background:white;font-variant-numeric:tabular-nums;text-align:right}
th,td{border-bottom:1px solid var(--line);padding:8px 10px}
th:first-child,td:first-child{text-align:left}
thead th,small,.note,footer,label{font-size:14px;color:var(--soft)}
thead th{font-weight:500}
tbody th{font-weight:550}
#totals tr[data-method=lexical]{background:#e0efe6}
#totals td{white-space:nowrap}
#totals button{font:inherit;font-variant-numeric:tabular-nums;background:none;color:var(--green);border:0;padding:0 3px;min-height:25px;text-decoration:underline;text-decoration-color:#89b7ab;text-underline-offset:3px}
#totals button:hover{color:var(--ink);text-decoration-color:currentColor}
.note{margin:8px 0}
#sample{max-width:730px}
#case{font:600 15px ui-monospace,Menlo,monospace}
.controls{justify-content:flex-start;gap:12px}
#question{background:var(--ink);color:white;border-radius:10px;padding:15px 18px;margin-bottom:12px}
#question .kicker,#question small{color:#c2e6d9}
#question h2{margin:6px 0 10px}
#question b{font-size:16px;margin-left:5px}
#proposal{color:#ffe5ae}
#answers{display:flex;gap:6px 28px;flex-wrap:wrap}
.duo{display:grid;grid-template-columns:1fr 1.09fr;gap:12px;align-items:start}
.panel{border:1px solid var(--line);background:white;border-radius:10px;padding:15px}
article+article{border-top:1px solid var(--line);margin-top:10px;padding-top:10px}
article:first-child small{color:var(--green);font-weight:600}
.quote{font-size:17px;line-height:1.4;letter-spacing:0;margin-top:3px}
#results th,#results td{font-size:14px;padding:9px 3px}
.tag{font-weight:600;border-radius:5px;padding:3px 6px;display:inline-block;font-size:13px}
.good{color:#005543;background:#e3f2e9}
.bad{color:var(--rust);background:#ffece5}
.warn{color:#765109;background:#fff1ca}
summary{font-weight:550;cursor:pointer;font-size:14px}
details{margin:12px 0 4px}
pre{font:13px/1.5 ui-monospace,Menlo,monospace;background:#f5f5f0;white-space:pre-wrap;padding:8px;margin:5px 0}
footer{border-top:1px solid var(--line);padding:14px 0 28px;margin-top:18px}
@media(max-width:950px){
  .duo{grid-template-columns:1fr}
  h1{font-size:29px}
  th,td{padding:7px 5px}
}
@media(max-width:760px){
  h1{font-size:26px}
  h2{font-size:20px}
  #totals tr{display:grid;grid-template-columns:repeat(var(--n),1fr)}
  #totals th,#totals td{padding:6px 0;text-align:center;font-size:13px;white-space:normal}
  #totals thead th{font-size:12px}
  #totals th:first-child{grid-column:1/-1;text-align:left;padding:8px 6px 0;border:0;font-size:14px}
  #totals thead th:first-child{display:none}
  .panel,#question{padding:11px}
  .bar{gap:7px}
  button,select{font-size:13px;padding:6px 8px}
  #results th:first-child{width:26%}
  #results td,#results th{font-size:13px;padding:7px 2px}
  .tag{font-size:12px;padding:3px 5px}
  header span{font-size:11px}
  .quote{font-size:16px}
}
@media(max-width:490px){
  #results tr{display:grid;grid-template-columns:1fr .88fr 1fr}
  #results tr:has(#other[hidden]),#results tbody tr:not(:has(td:nth-of-type(3))){grid-template-columns:1fr 1fr}
  #results tr th:first-child{grid-column:1/-1;border:0;width:auto;padding:6px 0 0}
  #results thead th:first-child{display:none}
  #results td,#results thead th{text-align:center;font-size:12px;padding:6px 1px}
  #totals thead th{font-size:11px}
  #totals button{padding:0}
  #results .tag{font-size:12px;padding:2px 3px}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 11</span></div></header>
<main>
<h1>Как обнаружить противоречие в источниках?</h1>
<p>Проверяем, к чему относится каждое значение. Два срока для разных условий могут быть верны одновременно. Два несовместимых срока для одного условия означают конфликт.</p>
<div class="bar">
  <nav id="scope" aria-label="Выбор набора">
    <button value="replay">Повтор опыта №10</button>
    <button value="test">Новые вопросы</button>
  </nav>
  <p class="note" id="sample"></p>
</div>
<table id="totals" aria-label="Результаты по всему набору"><thead><tr id="titles"></tr></thead><tbody id="counts"></tbody></table>
<p class="note"><span id="reading"></span> Нажмите на число, чтобы открыть пример. Повторное нажатие покажет следующий.</p>
<div class="bar">
  <h2>Разбор примера</h2>
  <nav aria-label="Навигация">
    <button id="prev" aria-label="Предыдущий пример">←</button>
    <label>Вопрос <select id="case"></select></label>
    <button id="next" aria-label="Следующий пример">→</button>
  </nav>
</div>
<div class="bar controls">
  <label>Вариант <select id="variant"></select></label>
  <label>Ответ <select id="expected"></select></label>
  <label>Порядок записей <select id="order"></select></label>
</div>
<section aria-live="polite">
  <div id="question">
    <span class="kicker" id="caption"></span>
    <h2 lang="en" id="query"></h2>
    <div id="answers">
      <span><small>Предложенный ответ</small> <b lang="en" id="proposal"></b></span>
      <span><small>Эталон</small> <b id="gold"></b></span>
    </div>
  </div>
  <div class="duo">
    <section class="panel">
      <article><small>К чему относится вопрос</small><p class="quote" id="link" lang="en"></p></article>
      <article><small>Запись 1</small><p class="quote" id="first" lang="en"></p><small id="words1"></small></article>
      <article><small>Запись 2</small><p class="quote" id="second" lang="en"></p><small id="words2"></small></article>
    </section>
    <section class="panel">
      <table id="results" aria-label="Проверка выбранного ответа">
        <thead><tr><th>Проверка</th><th>Вердикт</th><th>Итог</th><th id="other">В обратном порядке</th></tr></thead>
        <tbody id="methods"></tbody>
      </table>
      <p class="note" id="explain"></p>
      <p class="note">Пропускаем только подтверждённые ответы. Неверный формат тоже останавливает ответ, но не выявляет причину ошибки.</p>
      <details>
        <summary>Исходные ответы моделей</summary>
        <p class="note">S — подтверждено, W — другое значение, C — конфликт, M — нет данных.</p><div id="raw"></div>
      </details>
    </section>
  </div>
</section>
<details>
  <summary>Что видит проверка</summary>
  <p class="note">Во всех примерах уже известны роли фрагментов. Первый задаёт условие, две следующие записи дают значения. Вопрос и предложенный ответ фиксированы для каждой проверки.</p>
  <p class="note">«Фраза есть в тексте» ищет ответ в записях. «Сравнение слов» исключает частые слова, слова вопроса и ответа, затем сравнивает оставшиеся слова из условия с каждой записью. Обе модели выносят вердикт по тому же материалу.</p>
</details>
<footer>Только синтетические примеры · Qwen2.5 Instruct, 4-bit · Работает без сети.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),rows=JSON.parse($('data').textContent);
const names={span:'Фраза есть в тексте',lexical:'Сравнение слов','1.5B':'Qwen 1.5B','3B':'Qwen 3B'};
const verdict={support:'Подтверждено',wrong:'Другое значение',conflict:'Конфликт',missing:'Нет данных',invalid:'Сбой формата'};
const variants={base:'Исходные записи',link:'Заменено условие',map:'Значения переставлены',both:'Обе замены',
  support:'Верный ответ',wrong:'Чужое значение',conflict:'Конфликт записей',missing:'Нет нужной записи',agree:'Обе записи согласны'};
const labels={wrong:'Неверный',support:'Верный',original:'Исходный',reverse:'Обратный'};
const reasons={
  support:'Подходящая запись подтверждает ответ. Противоречий по этому условию нет.',
  wrong:'У нужного условия другое значение. Фраза с предложенным ответом относится к другому случаю.',
  conflict:'Записи расходятся по одному условию. Без правила приоритета выбрать значение нельзя.',
  missing:'Ни одна запись не даёт значения для нужного условия.'};
function node(tag,text,css){
  const n=document.createElement(tag);
  if(text!==undefined)n.textContent=text;
  if(css)n.className=css;
  return n;
}
function summarize(group,test){
  const titles=test?
    ['Проверка','Приняты верные','Ложные одобрения','Приняты при конфликте','Конфликт выявлен','Сбой формата']:
    ['Проверка','Приняты верные','Ложные одобрения','Верный вердикт','Сбой формата'];
  $('totals').style.setProperty('--n',titles.length-1);
  $('titles').replaceChildren(...titles.map(t=>node('th',t)));
  $('sample').textContent=test?
    'Каждый из 20 вопросов проверили в пяти вариантах. Для каждого дважды показали одни и те же записи в разном порядке.':
    'В опыте №10 обе ссылки нашлись для 48 верных и 40 неверных ответов. Ещё 8 неверных ответов остались без пары ссылок и сюда не попали.';
  $('reading').textContent=test?
    'Верный ответ и распознанный конфликт засчитываем, если проверка верна в обоих порядках. Для ложного одобрения достаточно одного порядка. Сбой формата учитываем, если он возник хотя бы в одном порядке.':
    'Ложное одобрение означает, что проверка приняла неверный ответ. Верный вердикт требует точного совпадения с эталоном, включая причину отклонения. Сбой формата не подтверждает ответ.';
  $('counts').replaceChildren();
  const all={};
  for(const r of group){
    const key=r.id+'|'+r.variant+'|'+r.expected;
    (all[key]??=[]).push(r);
  }
  const pairs=Object.values(all),yes=pairs.filter(g=>g[0].expected==='support');
  const no=pairs.filter(g=>g[0].expected!=='support'),conflict=no.filter(g=>g[0].expected==='conflict');
  function rate(arr,fn,select=()=>true){
    const hits=arr.filter(fn);
    const cell=node('td'),text=arr.length?hits.length+' / '+arr.length:'—';
    if(!hits.length)cell.textContent=text;
    else{
      const b=node('button',text);
      b.onclick=()=>{
        const idx=hits.findIndex(g=>g.includes(currentRow));
        choose(hits[(idx+1)%hits.length].find(select));
        b.focus({preventScroll:true});
      };
      cell.append(b);
    }
    return cell;
  }
  for(const [m,name] of Object.entries(names)){
    const tr=node('tr');
    tr.dataset.method=m;
    const matches=k=>r=>r.decisions[m]===k;
    const accept=matches('support');
    const cells=[rate(yes,g=>g.every(accept)),rate(no,g=>g.some(accept),accept)];
    if(test)cells.push(rate(conflict,g=>g.some(accept),accept),rate(conflict,g=>g.every(matches('conflict'))));
    else cells.push(rate(pairs,g=>g.every(matches(g[0].expected))));
    cells.push(rate(pairs,g=>g.some(matches('invalid')),matches('invalid')));
    cells.forEach((cell,i)=>{
      const b=cell.firstChild;
      if(b.tagName==='BUTTON')b.setAttribute('aria-label',[name,titles[i+1],b.textContent,'Показать пример'].join(' · '));
    });
    tr.append(node('th',name),...cells);
    $('counts').append(tr);
  }
}
let currentRow;
function show(r,group){
  currentRow=r;
  $('caption').textContent=r.id.toUpperCase()+' · '+variants[r.variant];
  $('query').textContent=r.query;
  $('proposal').textContent=r.text;
  $('link').textContent=r.link;
  $('first').textContent=r.facts[0];
  $('second').textContent=r.facts[1];
  for(const i of [0,1]){
    $('words'+(i+1)).textContent=r.overlap?'Общие слова с условием · '+(r.overlap[i].join(', ')||'нет'):'';
  }
  $('gold').textContent=verdict[r.expected];
  $('explain').textContent=reasons[r.expected];
  $('methods').replaceChildren();
  $('raw').replaceChildren();
  const other=group.find(x=>x.id===r.id&&x.variant===r.variant&&x.expected===r.expected&&x.order!==r.order);
  $('other').hidden=!other;
  for(const [m,name] of Object.entries(names)){
    const tr=node('tr'),d=r.decisions[m];
    tr.dataset.method=m;
    const accept=d==='support',positive=r.expected==='support';
    const label=accept?(positive?'Принят':'Ложно принят'):(positive?'Потерян':'Отклонён');
    const badge=node('td');
    badge.append(node('span',label,'tag '+(accept!==positive?'bad':d===r.expected?'good':'warn')));
    tr.append(node('th',name),node('td',verdict[d]),badge);
    if(other)tr.append(node('td',verdict[other.decisions[m]]));
    $('methods').append(tr);
    if(m in r.raw)$('raw').append(node('small',name),node('pre',r.raw[m]||'∅'));
  }
  const i=group.indexOf(r);
  $('prev').onclick=()=>choose(group[(i+group.length-1)%group.length]);
  $('next').onclick=()=>choose(group[(i+1)%group.length]);
  $('next').disabled=$('prev').disabled=group.length===1;
}
function choose(values){
  const candidates=rows.filter(r=>r.id===values.case);
  const scope=values.scope||candidates[0]?.scope||'replay';
  let group=rows.filter(r=>r.scope===scope);
  if(!group.length)group=rows.filter(r=>r.scope===rows[0].scope);
  const test=group[0].scope==='test';
  for(const b of $('scope').children){
    b.setAttribute('aria-pressed',b.value===group[0].scope);
    b.disabled=!rows.some(r=>r.scope===b.value);
    b.onclick=()=>choose(b.value==='test'?{scope:'test',variant:'conflict'}:{scope:'replay',case:'b23',variant:'base',expected:'wrong'});
  }
  if(currentRow?.scope!==group[0].scope)summarize(group,test);
  let filtered=group;
  for(const [field,id] of [['id','case'],['variant','variant'],['expected','expected'],['order','order']]){
    const options=[...new Set(filtered.map(r=>r[field]))];
    const current=values[id]??values[field];
    const selected=options.includes(current)?current:options[0];
    $(id).replaceChildren(...options.map(v=>new Option((id==='case'?v:id==='variant'?variants[v]:labels[v])||v,v,false,v===selected)));
    $(id).parentElement.hidden=(id==='expected'&&test)||(id==='order'&&!test);
    $(id).disabled=options.length===1;
    $(id).onchange=()=>choose({scope:group[0].scope,case:$('case').value,variant:$('variant').value,
      expected:$('expected').value,order:$('order').value});
    filtered=filtered.filter(r=>r[field]===selected);
  }
  const r=filtered[0];
  show(r,group);
  const key={case:r.id,variant:r.variant,expected:r.expected,order:r.order,scope:r.scope};
  history.replaceState(null,'','#'+new URLSearchParams(key));
}
function openCase(){
  const params=Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  choose(Object.keys(params).length?params:{case:'b23',variant:'base',expected:'wrong'});
}
addEventListener('hashchange',openCase);
openCase();
</script>
</body>
</html>
"""
