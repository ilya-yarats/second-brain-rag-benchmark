"""Offline comparison of validity intervals and source decisions from plain prose."""
import json


def comparisons(extractions, decisions):
    cases = {}

    def record(group, row):
        method = row['method']
        if method in group:
            raise ValueError(f"Duplicate {method} for {row['id']}")
        group[method] = {k: row[k] for k in ('pred', 'raw', 'correct')}

    for row in extractions:
        meta = {k: row[k] for k in ('id', 'split', 'question')}
        case = cases.setdefault(row['id'], dict(**meta, notes={}, probes={}))
        if any(case[k] != v for k, v in meta.items()):
            raise ValueError('Changed question or split')
        rank, arm = row['rank'], row['arm']
        note = case['notes'].setdefault(rank, dict(gold=row['gold'], arms={}))
        variant = note['arms'].setdefault(arm, dict(body=row['body'], methods={}))
        if row['body'] != variant['body'] or row['gold'] != note['gold']:
            raise ValueError('Changed evidence or target')
        record(variant['methods'], row)
    if not cases or any('plain' not in n['arms'] for c in cases.values() for n in c['notes'].values()):
        raise ValueError('Missing original prose')
    for row in decisions:
        case = cases[row['id']]
        probes = case['probes'].setdefault(row['probe'], {})
        sample = {k: row[k] for k in ('stamp', 'ranks', 'gold')}
        decision = probes.setdefault(row['order'], dict(**sample, methods={}))
        if any(decision[k] != v for k, v in sample.items()):
            raise ValueError('Inconsistent source comparison')
        if (sorted(row['ranks']) != sorted(case['notes'])
                or row['gold'] is not None and row['gold'] not in row['ranks']):
            raise ValueError('Missing or duplicate source')
        record(decision['methods'], row)
    return list(cases.values())


def render(extractions, decisions):
    data = json.dumps(comparisons(extractions, decisions), separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False)
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Срок действия в обычном тексте · Second Brain</title>
<style>
:root{--ink:#133d34;--muted:#4b665f;--leaf:#00634d;--mint:#e5f1e9;--line:#d2dfd8;--clay:#973a1c}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f7f6f0;color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
main,header>div{width:min(1080px,94%);margin:auto}
header{background:var(--ink);color:white;padding:14px 0}
header b{font-size:17px}
header span,.eyebrow{font-size:12px;letter-spacing:1.2px}
header>div,.bar,nav{display:flex;align-items:center;justify-content:space-between;gap:9px;flex-wrap:wrap}
h1,h2,h3,p{margin:0}
h1,h2{font:normal 34px/1.17 Georgia,serif;letter-spacing:-.4px}
h1{margin:18px 0 8px}
h2{font-size:22px;line-height:1.3;letter-spacing:0}
h3{font-size:16px}
.bar{margin:16px 0 10px}
nav{justify-content:flex-start;gap:4px}
button{background:white;color:var(--ink);font:inherit;font-size:14px;padding:7px 12px;border:1px solid #acc5b9;border-radius:6px;min-height:36px;cursor:pointer}
button[aria-pressed=true]{background:var(--leaf);border-color:var(--leaf);color:white}
button:hover{box-shadow:0 0 0 1px var(--leaf)}
:focus-visible{outline:3px solid #9e6614;outline-offset:3px}
[hidden]{display:none!important}
#case{display:grid;grid-template-columns:repeat(18,1fr)}
#case button{font:550 14px ui-monospace,Menlo,monospace;padding:5px 2px}
#question{background:var(--ink);color:white;border-radius:10px;padding:12px 18px;margin:12px 0}
#question small{color:#bde9d6}
#question h2{margin-top:4px}
#view button{font-weight:620}
.duo{display:grid;grid-template-columns:1fr 1.2fr;align-items:start;gap:12px}
.panel{border:1px solid var(--line);border-radius:10px;background:white;padding:15px}
.panel h3{margin-bottom:7px}
article+article{border-top:1px solid var(--line);padding-top:12px;margin-top:12px}
.prose{white-space:pre-wrap;line-height:1.55;font-size:16px;margin:4px 0 10px}
mark{color:#613806;background:#ffedbc}
.target{background:var(--mint);font-weight:550;padding:10px 12px;border-radius:6px;font-variant-numeric:tabular-nums;margin-top:8px}
small,.hint,footer{font-size:14px;color:var(--muted)}
table{font-variant-numeric:tabular-nums;border-collapse:collapse;text-align:right;width:100%;background:white}
th,td{border-bottom:1px solid var(--line);padding:8px}
th:first-child,td:first-child{text-align:left}
thead th{font-size:14px;color:var(--muted);font-weight:500}
tbody th{font-weight:550}
#results th,#results td{padding:8px 4px}
#results td:last-child{width:78px}
.good,.bad{display:inline-block;font-weight:600;font-size:13px;border-radius:5px;padding:2px 6px}
.good{color:#005d45;background:#e4f3ea}
.bad{color:var(--clay);background:#ffede4}
details{margin-top:10px}
summary{cursor:pointer;font-weight:550;font-size:14px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.45 ui-monospace,Menlo,monospace;background:#f2f5f2;padding:8px;border-radius:5px;margin:2px 0 8px}
.hint{margin-top:9px}
#totals{border-top:1px solid var(--line)}
footer{padding:13px 0 28px;border-top:1px solid var(--line);margin-top:16px}
@media(max-width:940px){#case{grid-template-columns:repeat(9,1fr)}.duo{grid-template-columns:1fr 1.35fr}h1{font-size:28px}}
@media(max-width:810px){.duo{grid-template-columns:1fr}.bar{gap:8px}h2{font-size:20px}}
@media(max-width:610px){
  #case{grid-template-columns:repeat(6,1fr)}
  .panel,#question{padding:11px}
  h1{font-size:26px}header span{font-size:11px}
  button{padding:5px 7px}
  #results th,#results td,th,td{font-size:13px;padding:7px 3px}
  #results td:last-child{width:64px}
  #results tbody th{width:33%}
  .good,.bad{font-size:12px;padding:2px 4px}
  #totals{table-layout:fixed}
  #totals th:first-child{width:28%}
  #totals th{font-size:12px}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 09</span></div></header>
<main>
<h1>Когда действовало правило?</h1>
<p>Сравните, как разные методы находят начало и конец срока в обычном тексте. Затем проверьте, удаётся ли выбрать нужную заметку на конкретную дату.</p>
<div class="bar"><nav id="split" aria-label="Набор примеров"></nav><nav id="view" aria-label="Задача"></nav></div>
<nav id="case" aria-label="Пример"></nav>
<div id="question"><small class="eyebrow" id="caption"></small><h2 lang="en" id="query"></h2></div>
<div class="bar">
  <nav id="rank" aria-label="Номер заметки"></nav><nav id="arm" aria-label="Вариант текста"></nav>
  <nav id="probe" aria-label="Дата вопроса"></nav><nav id="order" aria-label="Порядок заметок"></nav>
</div>
<div class="duo">
  <section class="panel"><div id="notes"></div><p class="target" id="target"></p><p class="hint" id="why"></p></section>
  <section class="panel">
    <h3 id="heading"></h3>
    <table><thead><tr><th>Метод</th><th id="column"></th><th>Оценка</th></tr></thead><tbody id="results"></tbody></table>
    <details id="responses"><summary>Исходные ответы моделей</summary><div id="raw"></div></details>
    <p class="hint" id="tip"></p>
  </section>
</div>
<div class="bar"><h2 id="title"></h2></div>
<table id="totals"><thead id="cols"></thead><tbody id="counts"></tbody></table>
<p class="hint" id="limits"></p>
<section id="consistency" hidden>
<div class="bar"><h3>Если требовать совпадения в обоих порядках</h3></div>
<table><thead><tr><th>Метод</th><th>Верный выбор</th><th>Верный отказ</th><th>Обе даты</th></tr></thead>
<tbody id="both"></tbody></table>
<p class="hint">Первые два столбца учитывают каждую дату один раз. У одиночной заметки только один порядок. В последнем столбце для каждой пары правил проверяем две даты внутри разных сроков и оба порядка. При программном выборе найденные сроки используются повторно. Отказ возможен и при пропуске одного из сроков.</p>
</section>
<details><summary>Как работают методы</summary>
  <p class="hint">Один метод берёт первые две полные даты. Другой ищет слова, указывающие на начало и конец действия правила. Qwen2.5 1.5B и 3B определяют срок по каждой заметке отдельно.</p>
  <p class="hint">В комбинированных вариантах сначала ищем слова о сроках. Если поиск не дал результата, сверяем обе даты модели с текстом. Если обнаружены слова о проекте или отмене, срок не принимаем.</p>
  <p class="hint">Для выбора источника сравниваем дату вопроса с найденными сроками. В прямом запросе модель сразу выбирает заметку. В контрольном варианте программе заранее известны верные сроки.</p>
</details>
<footer>Синтетические данные · Qwen2.5 Instruct, 4-bit · Страница работает без сети.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),data=JSON.parse($('data').textContent);
const labels={test:'Контрольные примеры',dev:'Разработка',dates:'1. Срок действия',sources:'2. Выбор источника',
  plain:'Исходный текст',noise:'С датой сканирования',orig:'Исходный порядок',reverse:'Обратный порядок'};
const names={first:'Первые даты',cues:'По словам','1.5B':'Qwen 1.5B','3B':'Qwen 3B',
  guard1:'Слова + 1.5B',guard3:'Слова + 3B',direct1:'Напрямую 1.5B',direct3:'Напрямую 3B',oracle:'Контроль'};
const hash=new URLSearchParams(location.hash.slice(1));
const initial=data.find(d=>d.id===hash.get('case'))||data.find(d=>d.split==='test')||data[0];
const state={split:initial.split,case:initial.id,view:hash.get('view')||(hash.has('probe')?'sources':'dates'),
  rank:hash.get('rank'),arm:hash.get('arm'),probe:hash.get('probe'),order:hash.get('order')};
function el(tag,text,cls){
  const node=document.createElement(tag);
  if(text!==undefined)node.textContent=text;
  if(cls)node.className=cls;
  return node;
}
function menu(key,options,show=v=>labels[v]||v,hideSingle=true){
  const root=$(key),focused=root.contains(document.activeElement);
  if(!options.includes(state[key]))state[key]=options[0];
  root.hidden=!options.length||(hideSingle&&options.length===1);
  root.replaceChildren();
  for(const v of options){
    const b=el('button',show(v));
    b.value=v;
    b.setAttribute('aria-pressed',v===state[key]);
    b.onclick=()=>{state[key]=v;refresh()};
    root.append(b);
  }
  if(focused)root.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
}
const date=s=>s.split('-').reverse().join('.');
const duration=d=>d?d.map(date).join(' – '):'Срок не выделен';
const source=n=>n===null?'Отказ':n===-1?'Ошибка формата':'Заметка ['+n+']';
function prose(rank,body,extra,interval){
  const card=el('article'),p=el('p',undefined,'prose');
  p.lang='en';
  if(extra&&body.includes(extra)){
    const pos=body.indexOf(extra);
    if(pos)p.append(el('mark',body.slice(0,pos)));
    p.append(extra);
    if(pos+extra.length<body.length)p.append(el('mark',body.slice(pos+extra.length)));
  }else p.textContent=body;
  card.append(el('h3',source(rank)),p);
  if(interval!==undefined)card.append(el('small',interval?'Эталонный срок · '+duration(interval):'Полный срок неизвестен'));
  $('notes').append(card);
}
function results(row,isSource){
  $('heading').textContent=isSource?'Какую заметку выбрали?':'Какие даты нашли?';
  $('column').textContent=isSource?'Решение':'Период';
  $('results').replaceChildren();$('raw').replaceChildren();
  for(const m of Object.keys(names)){
    const r=row.methods[m];
    if(!r)continue;
    const line=el('tr');line.dataset.method=m;
    line.append(el('th',names[m]),el('td',isSource?source(r.pred):duration(r.pred)));
    const grade=el('td');
    grade.append(el('span',r.correct?'Верно':'Ошибка',r.correct?'good':'bad'));
    line.append(grade);$('results').append(line);
    if(r.raw!==null)$('raw').append(el('small',names[m]),el('pre',r.raw||'∅'));
  }
  $('responses').hidden=!$('raw').childElementCount;
  $('tip').textContent=isSource?'Оцениваем выбор источника. Текст ответа на вопрос здесь не проверяется.':
    'Зачёт требует совпадения обеих дат. Если срок неизвестен, для модели засчитывается только корректный отказ UNKNOWN. Ошибка формата не считается отказом.';
}

function intervals(item){
  $('probe').hidden=$('order').hidden=true;
  menu('rank',Object.keys(item.notes),source);
  const note=item.notes[state.rank];
  menu('arm',['plain','noise'].filter(k=>note.arms[k]));
  const row=note.arms[state.arm];
  prose(state.rank,row.body,state.arm==='noise'?note.arms.plain.body:null);
  $('target').textContent=note.gold?'Эталонный срок · '+duration(note.gold):'Полный срок установить нельзя';
  $('why').textContent=state.arm==='noise'?'Дата сканирования копии не меняет срок действия правила.':
    'Границы включают первый и последний дни действия правила. При извлечении срока каждая модель видела только абзац. Вопрос показан для ориентира.';
  if(item.split==='dev')$('why').append(' Выбор источника проверяли только на контрольных примерах.');
  results(row,false);
}
function selection(item){
  $('rank').hidden=$('arm').hidden=true;
  menu('probe',['early','edge','late','unknown'].filter(k=>item.probes[k]),
    k=>date(Object.values(item.probes[k])[0].stamp),false);
  const orders=item.probes[state.probe];
  menu('order',['orig','reverse'].filter(o=>orders[o]));
  const row=orders[state.order];
  for(const rank of row.ranks){
    const note=item.notes[rank];
    prose(rank,note.arms.plain.body,null,note.gold);
  }
  const overlap=row.ranks.filter(rank=>{
    const d=item.notes[rank].gold;
    return d&&d[0]<=row.stamp&&row.stamp<=d[1];
  });
  const reason=row.gold!==null?'Применяем правило из заметки ['+row.gold+']':overlap.length>1?'Две версии действуют одновременно':
    row.ranks.some(k=>!item.notes[k].gold)?'Нет полного срока':'Ни одна версия не действует';
  $('target').textContent=date(row.stamp)+' · '+reason+(row.gold===null?' · Нужен отказ':'');
  $('why').textContent='Даты под текстом служат для сверки. Модели получают исходный текст, а номера заметок сохраняются при перестановке.';
  results(row,true);
}
function stability(group,isSource){
  $('consistency').hidden=!isSource;
  $('both').replaceChildren();
  if(!isSource)return;
  const probes=group.flatMap(c=>Object.values(c.probes).map(p=>Object.values(p)));
  const pairs=group.filter(c=>c.probes.early&&c.probes.late)
    .map(c=>[...Object.values(c.probes.early),...Object.values(c.probes.late)]);
  for(const m of Object.keys(names)){
    const line=el('tr');
    line.dataset.method=m;
    line.append(el('th',names[m]));
    const groups=[probes.filter(p=>p[0].gold!==null),probes.filter(p=>p[0].gold===null),pairs];
    for(const rows of groups){
      const ok=rows.filter(p=>p.every(row=>row.methods[m]?.correct)).length;
      line.append(el('td',ok+' / '+rows.length));
    }
    $('both').append(line);
  }
}
function summary(group,isSource){
  stability(group,isSource);
  const samples=isSource?group.flatMap(c=>Object.values(c.probes).flatMap(p=>Object.values(p))):
    group.flatMap(c=>Object.values(c.notes));
  const columns=isSource?['Верный выбор','Верный отказ']:
    ['Срок','Срок с лишней датой','Отказ','Отказ с лишней датой'];
  const header=el('tr');
  for(const title of ['Метод',...columns])header.append(el('th',title));
  $('cols').replaceChildren(header);$('counts').replaceChildren();
  for(const m of Object.keys(names)){
    const line=el('tr'),counts=[];
    line.dataset.method=m;
    line.append(el('th',names[m]));
    for(const absent of [false,true]){
      const rows=samples.filter(r=>(r.gold===null)===absent);
      for(const arm of isSource?[null]:['plain','noise']){
        const values=rows.map(r=>(isSource?r:r.arms[arm])?.methods[m]).filter(Boolean);
        counts.push(values.length);
        line.append(el('td',values.length?values.filter(r=>r.correct).length+' / '+values.length:'—'));
      }
    }
    if(counts.some(n=>n))$('counts').append(line);
  }
  $('title').textContent=(isSource?'Выбор источника':'Извлечение сроков')+' · '+labels[state.split].toLowerCase();
  $('limits').textContent=isSource?
    'Каждая дата и каждый порядок учитываются отдельно. Перестановка заметок не создаёт нового независимого вопроса. В правом столбце только случаи, когда верный выбор невозможен.':
    'Слева — точные сроки в заметках, где известны обе даты. Справа — верные отказы в остальных заметках. Вариант с лишней датой добавляет к тому же тексту дату сканирования.';
}
function refresh(){
  menu('split',['test','dev'].filter(k=>data.some(c=>c.split===k)));
  const group=data.filter(c=>c.split===state.split);
  menu('case',group.map(c=>c.id).sort());
  const item=group.find(c=>c.id===state.case);
  menu('view',Object.keys(item.probes).length?['dates','sources']:['dates'],undefined,false);
  const isSource=state.view==='sources';
  $('caption').textContent=item.id+' · '+(isSource?'Выбор источника':'Извлечение срока');
  $('query').textContent=item.question;
  $('notes').replaceChildren();
  if(isSource)selection(item);else intervals(item);
  summary(group,isSource);
  const keys=['case','view',...(isSource?['probe','order']:['rank','arm'])];
  history.replaceState(null,'','#'+new URLSearchParams(keys.map(k=>[k,state[k]])));
}
refresh();
</script>
</body>
</html>
"""
