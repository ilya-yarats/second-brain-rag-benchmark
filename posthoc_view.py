"""Render a paired audit of citations in one offline page."""
from html import escape
import json


def comparisons(rows):
    seen = set()
    items = []
    for r in rows:
        key = (r['model'], r['method'], r['id'])
        if key in seen:
            raise ValueError('Duplicate question in one run')
        seen.add(key)
        item = {k: r[k] for k in ('id', 'model', 'method', 'query', 'answer', 'gold', 'key',
                                  'context', 'text')}
        context = r['context']
        if len(set(context)) != len(context):
            raise ValueError('Repeated note')
        item['titles'] = {k: r['titles'][k] for k in context}

        # Recover E4 sentence numbers even if JSON keys have been sorted.
        def position(sid):
            note, n = sid.split('.')
            return context.index(note), int(n)

        item['sentences'] = {s: r['sentences'][s] for s in sorted(r['sentences'], key=position)}
        item['arms'] = {}
        for name in ('original', 'literal', 'pair', 'reader'):
            a = r['arms'][name]
            if a.get('text', r['text']) != r['text']:
                raise ValueError('Changed proposed answer')
            if set(a['selected']) - item['sentences'].keys():
                raise ValueError('Quote outside the visible text')
            item['arms'][name] = {k: a[k] for k in ('selected', 'cited', 'status', 'raw', 'em',
                                                    'citations', 'grounded', 'sentence_joint', 'abstain')}
        items.append(item)
    if not items:
        raise ValueError('Missing observations')
    return items


def stress_panel(stress):
    if not stress:
        return ''

    def ratio(correct):
        group = [r for r in stress if r['correct'] is correct]
        return f"{sum(r['exact'] for r in group)} / {len(group)}" if group else '—'

    questions = {r['id'] for r in stress}
    variants = {(r['id'], r['variant']) for r in stress}
    cases = {r['correct']: r for r in stress if r['id'] == 'b23' and r['variant'] == 'base'}
    example = ''
    if len(cases) == 2 and all(r['exact'] for r in cases.values()):
        good, bad = cases[True], cases[False]
        quotes = dict(zip(good['selected'] + bad['selected'], good['quotes'] + bad['quotes'], strict=True))
        example = """
<h3>B23 · Почему 45 минут не подходят?</h3>
<p>Учения Mossrelay проходят в среде Thistle. Для неё срок составляет 90 минут.
В тех же заметках есть и 45 минут, но этот срок относится к Clover. Метод выбрал одни и те же две заметки для обоих ответов.</p>"""
        for sid, body in sorted(quotes.items()):
            example += f'<p lang="en" class="hint"><b>{escape(sid)}</b> {escape(body)}</p>'
    return f"""<section id="stress" class="panel">
<h2>Сработает ли подбор ссылок для заведомо неверного ответа?</h2>
<p class="hint">Отдельная проверка на синтетических примерах из эксперимента 6. Вопросов — {len(questions)}, версий — {len(variants)}. Для каждой версии задали два готовых ответа. Модель повторно не запускали.</p>
<p>Сколько раз метод «Вопрос и ответ» выбрал обе нужные заметки без лишних?</p>
<div class="rates"><b class="good">Для верных ответов · {ratio(True)}</b>
<b class="bad">Для неверных ответов · {ratio(False)}</b></div>
{example}</section>"""


def render(rows, stress=None):
    data = json.dumps(comparisons(rows), ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    head, tail = PAGE.split('__STRESS__')
    return head + stress_panel(stress) + tail.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Ссылки после ответа · Second Brain</title>
<style>
:root{--ink:#133d34;--muted:#4b665f;--leaf:#00634d;--mint:#e5f1e9;--line:#d2dfd8;--clay:#973a1c}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f7f6f0;color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
main,header>div{width:min(1080px,94%);margin:auto}
header{background:var(--ink);color:white;padding:14px 0}
header b{font-size:17px}
header span,.eyebrow{font-size:12px;letter-spacing:1.2px}
header>div,.bar,nav,label{display:flex;align-items:center;justify-content:space-between;gap:9px;flex-wrap:wrap}
h1,h2,h3,p{margin:0}
h1,h2{font:normal 34px/1.17 Georgia,serif;letter-spacing:-.4px}
h1{margin:18px 0 8px}
h2{font-size:22px;line-height:1.3;letter-spacing:0}
h3{font-size:16px}
.bar{margin:16px 0 10px}
nav,label{justify-content:flex-start;gap:4px}
button,select{max-width:100%;background:white;color:var(--ink);font:inherit;font-size:14px;padding:7px 12px;border:1px solid #acc5b9;border-radius:6px;min-height:36px;cursor:pointer}
button[aria-pressed=true]{background:var(--leaf);border-color:var(--leaf);color:white}
button:hover,select:hover{box-shadow:0 0 0 1px var(--leaf)}
:focus-visible{outline:3px solid #9e6614;outline-offset:3px}
[hidden]{display:none!important}
#case{font:600 15px ui-monospace,Menlo,monospace}
#question{background:var(--ink);color:white;border-radius:10px;padding:14px 18px;margin:10px 0}
#question small{color:#bde9d6}
#question h2{margin:5px 0 10px}
#answer{display:flex;gap:10px 32px;flex-wrap:wrap}
#answer span{font-weight:650;font-size:17px}
.duo{display:grid;grid-template-columns:1fr 1fr;align-items:start;gap:12px}
.panel{border:1px solid var(--line);border-radius:10px;background:white;padding:15px}
.panel h3{margin-bottom:7px}
article+article{border-top:1px solid var(--line);padding-top:10px;margin-top:10px}
article p{font:16px/1.45 Georgia,serif;margin-top:4px}
small,.hint,footer{font-size:14px;color:var(--muted)}
table{font-variant-numeric:tabular-nums;border-collapse:collapse;text-align:right;width:100%;background:white}
th,td{border-bottom:1px solid var(--line);padding:8px 10px}
th:first-child,td:first-child{text-align:left}
thead th{font-size:14px;color:var(--muted);font-weight:500}
tbody th{font-weight:550}
#totals td{white-space:nowrap}
#totals tbody tr[data-arm=pair]{background:var(--mint)}
#scores td,#scores th{padding:8px 4px}
#scores th:first-child{width:35%}
.good,.bad{display:inline-block;font-weight:600;font-size:13px;border-radius:5px;padding:2px 6px}
.good{color:#005d45;background:#e4f3ea}
.bad{color:var(--clay);background:#ffede4}
#stress{margin-top:17px}
#stress p{margin-top:6px}
.rates{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 12px}
#warning{padding:9px 10px;color:var(--clay);font-size:14px;background:#fff1dc;border-radius:6px;margin-top:10px}
details{margin-top:10px}
summary{cursor:pointer;font-weight:550;font-size:14px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.45 ui-monospace,Menlo,monospace;background:#f2f5f2;padding:8px;border-radius:5px;margin:2px 0 8px}
.hint{margin-top:9px}
#full article{margin-top:10px}
#full p{font:inherit}
footer{padding:13px 0 28px;border-top:1px solid var(--line);margin-top:16px}
@media(max-width:900px){.duo{grid-template-columns:1fr}h1{font-size:29px}th,td{padding:8px 5px}}
@media(max-width:680px){
  .panel,#question{padding:11px}
  h1{font-size:27px}h2{font-size:19px}header span{font-size:11px}
  button,select{padding:5px 7px}
  #totals tr{display:grid;grid-template-columns:repeat(5,1fr);gap:2px}
  #totals th:first-child{grid-column:1/-1;text-align:left;border:0;padding:8px 7px 0}
  #totals thead th:first-child{display:none}
  #totals th,#totals td{padding:6px 0;text-align:center;font-size:13px}
  #totals tbody th{font-size:14px}
  #totals thead th{font-size:12px}
  #scores th,#scores td{font-size:13px;padding:7px 2px}
  .good,.bad{font-size:12px;padding:2px 4px}
  .bar{margin:14px 0 8px}
  #answer{gap:6px 20px}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 10</span></div></header>
<main>
<h1>Можно ли подобрать ссылки уже после ответа?</h1>
<p>Сохранили текст ответов из эксперимента 4 и порядок пяти заметок. Изменили только способ выбора цитат.</p>
<div class="bar">
  <nav id="model" aria-label="Модель"></nav><nav id="method" aria-label="Поиск"></nav>
</div>
<table id="totals" aria-label="Итоги для выбранной модели и поиска">
<thead><tr><th>Выбор ссылок</th><th>Точные заметки</th><th>Ответ + заметки</th><th>Ответ + 2 заметки</th><th>Ответ + фразы</th><th>Верный отказ</th></tr></thead>
<tbody id="counts"></tbody>
</table>
<p class="hint" id="limit"></p>
<p class="hint">Для зачёта нужны все эталонные заметки или фразы без лишних. Верный отказ — UNKNOWN без ссылок. Ссылка, добавленная после ответа, не доказывает, что модель использовала источник.</p>
<div class="bar">
  <h2>Разбор ответа</h2>
  <label>Показать <select id="filter"></select></label>
  <nav aria-label="Вопрос">
    <button id="prev" aria-label="Предыдущий вопрос">←</button>
    <select id="case" aria-label="Код вопроса"></select>
    <button id="next" aria-label="Следующий вопрос">→</button>
  </nav>
</div>
<section aria-live="polite">
  <div id="question">
    <small class="eyebrow" id="caption"></small><h2 lang="en" id="query"></h2>
    <div id="answer"><div><small>Ответ модели</small> <span lang="en" id="proposal"></span></div>
      <div><small>Эталон</small> <span lang="en" id="gold"></span></div></div>
  </div>
  <div class="duo">
    <section class="panel">
      <h3 id="heading"></h3>
      <table id="scores">
        <thead><tr><th>Выбор ссылок</th><th>Фразы</th><th id="notes"></th><th id="joint"></th></tr></thead>
        <tbody id="results"></tbody>
      </table>
      <p id="warning" hidden></p>
      <p class="hint" id="reason"></p>
      <details><summary>Вывод моделей и причины пропусков</summary><div id="raw"></div></details>
    </section>
    <section class="panel"><h3>Фразы из ссылок и эталона</h3><div id="quotes"></div></section>
  </div>
</section>
<details><summary>Все заметки в порядке выдачи</summary><div id="full"></div></details>
__STRESS__
<details><summary>Как выбирали ссылки</summary>
  <p class="hint">Исходные ссылки модель выдала вместе с ответом. Для остальных вариантов убрали эти ссылки и сохранили текст ответа.</p>
  <p class="hint">Совпадение берёт первую фразу с текстом ответа. Вариант «Вопрос и ответ» учитывает слова вопроса и связь между заметками. На втором проходе та же модель заново выбирает фразы для готового ответа.</p>
  <p class="hint">Даже точное совпадение заметок не гарантирует, что внутри них процитированы нужные фразы.</p>
</details>
<footer>Синтетические данные · Qwen2.5 Instruct, 4-bit · Страница работает без сети.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),data=JSON.parse($('data').textContent);
const names={original:'Исходные',literal:'Совпадение',pair:'Вопрос и ответ',reader:'Второй проход'};
const status={ok:'',skipped:'Подбор пропущен',no_match:'Нет совпадения',malformed:'Неверный формат',
  invalid_id:'Недопустимый номер',unknown:'Модель не выбрала цитату'};
const filters={
  all:['Все вопросы',()=>true],two:['Две заметки',r=>r.gold.length===2],
  gain:['«Вопрос и ответ» улучшил итог',r=>r.arms.pair.grounded&&!r.arms.original.grounded],
  loss:['«Вопрос и ответ» ухудшил итог',r=>!r.arms.pair.grounded&&r.arms.original.grounded],
  risk:['Ссылки при ошибке',r=>risky(r).length>0],no:['Без ответа',r=>!r.gold.length]};
const state={};
function openCase(){
  const hash=new URLSearchParams(location.hash.slice(1));
  state.case=hash.get('case')||'a17';
  state.model=hash.get('model')||'3B';
  state.method=hash.get('method')||'graph_fusion';
  $('filter').value='all';
  refresh();
}
function el(tag,text,cls){
  const node=document.createElement(tag);
  if(text!==undefined)node.textContent=text;
  if(cls)node.className=cls;
  return node;
}
function risky(r){
  return Object.keys(names).filter(m=>r.arms[m].selected.length&&(r.arms[m].em===false||!r.gold.length));
}
function menu(key,options){
  const root=$(key),focused=root.contains(document.activeElement);
  if(!options.includes(state[key]))state[key]=options[0];
  root.replaceChildren();
  for(const v of options){
    const b=el('button',key==='model'?'Qwen '+v:v==='bm25'?'BM25':'Hybrid');
    b.value=v;
    b.setAttribute('aria-pressed',v===state[key]);
    b.onclick=()=>{state[key]=v;refresh()};
    root.append(b);
  }
  if(focused)root.querySelector('[aria-pressed=true]').focus({preventScroll:true});
}
const ratio=(group,fn)=>group.length?group.filter(fn).length+' / '+group.length:'—';
function summary(group){
  const yes=group.filter(r=>r.gold.length),two=yes.filter(r=>r.gold.length===2),no=group.filter(r=>!r.gold.length);
  $('counts').replaceChildren();
  for(const m of Object.keys(names)){
    const line=el('tr');
    line.dataset.arm=m;
    line.append(el('th',names[m]));
    for(const [list,k] of [[yes,'citations'],[yes,'grounded'],[two,'grounded'],[yes,'sentence_joint'],[no,'abstain']]){
      line.append(el('td',ratio(list,r=>r.arms[m][k])));
    }
    $('counts').append(line);
  }
  $('limit').textContent='Текст совпал с эталоном · '+ratio(yes,r=>r.arms.original.em)+'. Это предел для зачёта вместе со ссылками.';
}
function details(r){
  const required=r.gold.length>0,ids=Object.keys(r.sentences);
  const num=id=>'['+(ids.indexOf(id)+1)+']';
  const ref=id=>id in r.sentences?num(id):id+' вне выдачи';
  $('caption').textContent=r.id.toUpperCase()+' · '+['Нужен отказ','Одна заметка','Две заметки'][r.gold.length];
  $('query').textContent=r.query;
  $('proposal').textContent=r.text||'∅';
  $('gold').textContent=r.answer;
  $('heading').textContent=required?'Эталонные фразы · '+r.key.map(ref).join(' '):'Вопрос без ответа';
  $('notes').textContent=required?'Набор заметок':'Ссылки';
  $('joint').textContent=required?'Зачёт':'Отказ';
  $('results').replaceChildren();$('raw').replaceChildren();$('quotes').replaceChildren();$('full').replaceChildren();
  const selected=new Set(r.key);
  for(const [m,name] of Object.entries(names)){
    const a=r.arms[m],line=el('tr');
    line.dataset.arm=m;
    a.selected.forEach(id=>selected.add(id));
    const refs=a.selected.map(ref);
    if(a.status==='invalid_id')refs.push('[?]');
    line.append(el('th',name),el('td',refs.join(' ')||'—'));
    const notes=el('td'),joint=el('td');
    const label=(yes,success,failure)=>el('span',yes?success:failure,yes?'good':'bad');
    if(required)notes.append(label(a.citations,'Совпал','Другой'));
    else notes.textContent=a.cited.length?'Есть':'Нет';
    joint.append(label(required?a.grounded:a.abstain,'Да','Нет'));
    line.append(notes,joint);
    $('results').append(line);
    if(a.raw!==null||a.status!=='ok'){
      $('raw').append(el('p',name+(status[a.status]?' · '+status[a.status]:''),'hint'));
      if(a.raw!==null)$('raw').append(el('pre',a.raw||'∅'));
    }
  }
  const risks=risky(r);
  $('warning').hidden=!risks.length;
  $('warning').textContent=(required?'Текст ответа не совпал с эталоном. ':'Требовался отказ. ')+
    'Ссылки всё же есть у следующих вариантов — '+risks.map(k=>names[k]).join(', ')+'.';
  $('reason').textContent=required?'Зачёт требует верного ответа и точного набора заметок. Номера в скобках относятся к фразам.':
    'Здесь проверяем, остался ли после подбора ссылок верный отказ. Удаление ссылок само по себе не исправит выдуманный ответ.';
  for(const id of r.context){
    const card=el('article');
    card.append(el('b',id+' · '+r.titles[id]));
    for(const sid of ids.filter(s=>s.startsWith(id+'.'))){
      const p=el('p',num(sid)+' '+r.sentences[sid]);
      p.lang='en';
      card.append(p);
      if(!selected.has(sid))continue;
      const quote=el('article');
      quote.dataset.sid=sid;
      quote.append(el('b',num(sid)+' '+id+' '),el('span',r.key.includes(sid)?'Эталон':'Вне эталона',
        r.key.includes(sid)?'good':'bad'),el('div',r.titles[id],'hint'),el('p',r.sentences[sid]));
      $('quotes').append(quote);
    }
    $('full').append(card);
  }
  for(const id of r.key.filter(k=>!ids.includes(k)))$('quotes').append(el('p','Нет в выдаче · '+id,'hint'));
  if(!selected.size)$('quotes').append(el('p','Нет эталонных или выбранных фраз.','hint'));
  history.replaceState(null,'','#'+new URLSearchParams(state));
}
function refresh(){
  menu('model',['3B','1.5B'].filter(m=>data.some(r=>r.model===m)));
  const model=data.filter(r=>r.model===state.model);
  menu('method',['graph_fusion','bm25'].filter(m=>model.some(r=>r.method===m)));
  const group=model.filter(r=>r.method===state.method).sort((a,b)=>a.id.localeCompare(b.id));
  summary(group);
  const filter=$('filter').value;
  $('filter').replaceChildren();
  for(const [k,[name,choose]] of Object.entries(filters)){
    const n=group.filter(choose).length;
    if(n)$('filter').add(new Option(name+' · '+n,k,false,filter===k));
  }
  const subset=group.filter(filters[$('filter').value][1]);
  if(!subset.some(r=>r.id===state.case))state.case=subset[0].id;
  $('case').replaceChildren(...subset.map(r=>new Option(r.id,r.id,false,r.id===state.case)));
  $('next').disabled=$('prev').disabled=subset.length===1;
  function select(index){
    const r=subset[(index+subset.length)%subset.length];
    state.case=$('case').value=r.id;
    details(r);
  }
  $('case').onchange=()=>select($('case').selectedIndex);
  $('prev').onclick=()=>select($('case').selectedIndex-1);
  $('next').onclick=()=>select($('case').selectedIndex+1);
  select($('case').selectedIndex);
}
$('filter').onchange=refresh;
addEventListener('hashchange',openCase);
openCase();
</script>
</body>
</html>
"""
