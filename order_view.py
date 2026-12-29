"""Offline, paired review of the two sentence orders in Experiment 7."""
import json

from benchmark import normalize
from bridge_run import PRIMARY
from order_run import METHODS, ORDERS, reverse_rows, sentences


def pairs(rows):
    """Share the unchanged evidence, verifying the reversal before drawing it."""
    groups = {}
    for row in rows:
        key = row['id'], row['model'], row['method'], row['arm']
        if row['method'] not in METHODS or row['arm'] not in PRIMARY:
            raise ValueError('Only answerable order comparisons are supported')
        group = groups.setdefault(key, {})
        if row['order'] in group:
            raise ValueError(f'Duplicate order at {key}')
        group[row['order']] = row
    if not groups:
        raise ValueError('No order comparisons')
    for key, group in groups.items():
        if set(group) != set(ORDERS):
            raise ValueError(f'Missing order at {key}')
        a, b = group['orig'], group['reverse']
        shared = ('id', 'model', 'method', 'arm', 'query', 'key', 'gold', 'target')
        if len(a['gold']) != 2 or any(a[k] != b[k] for k in shared):
            raise ValueError(f'Inconsistent pair at {key}')
        left, right = a['gold']
        context = a['context']
        if reverse_rows(context, right) != b['context']:
            raise ValueError(f'Not a pure reversal at {key}')
        notes = {n['rank']: n for n in context}
        rules = sentences(notes[right]['body'])
        result = {k: a[k] for k in shared}
        result.update(link=notes[left], title=notes[right]['title'], rules=rules,
                      others=[n for n in context if n['rank'] not in a['gold']],
                      changed=normalize(a['text']) != normalize(b['text']),
                      identical=bool(a['selected']) and a['selected'] == b['selected'])
        if result['identical'] and a['raw'] != b['raw']:
            raise ValueError(f'Conflicting outputs for one saved input at {key}')
        for order, row in group.items():
            if row['selected'] and (row['method'] != 'filter' or row['selected'] not in rules
                                    or row.get('selected_rank', right) != right):
                raise ValueError(f'Unexpected filter selection at {key}')
            result[order] = {k: row[k] for k in
                             ('selected', 'raw', 'refs', 'match', 'complete', 'exact', 'joint', 'refusal')}
            result[order]['slot'] = row.get('slot')
        yield result


def render(rows):
    payload = json.dumps(list(pairs(rows)), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return PAGE.replace('__DATA__', payload.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Порядок правил · Second Brain</title>
<style>
:root{--ink:#143c34;--soft:#506961;--green:#00654c;--tint:#e4efe8;--line:#cfddd6;--rust:#9c3b17}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f7f6f0;color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
main,header>div{width:min(1080px,94%);margin:auto}
header{background:var(--ink);color:white;padding:14px 0}
header b{font-size:17px}
header span{font-size:12px;letter-spacing:1.4px}
header>div,.bar,nav,.score{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
h1,h2,h3,p,pre{margin:0}
h1,h2{font:normal 35px/1.17 Georgia,serif;letter-spacing:-.45px}
h2{font-size:22px;letter-spacing:0;line-height:1.3}
h3{font-size:16px}
.bar{margin:16px 0 9px}
nav{justify-content:flex-start;gap:5px}
button{font:inherit;font-size:14px;cursor:pointer;border:1px solid #b4c9be;background:white;color:var(--ink);border-radius:6px;padding:7px 11px;min-height:36px}
button[aria-pressed=true]{background:var(--green);border-color:var(--green);color:white}
button:hover{border-color:var(--green);box-shadow:0 0 0 1px var(--green)}
:focus-visible{outline:3px solid #a26704;outline-offset:3px}
#case button{font:550 14px ui-monospace,Menlo,monospace;padding:6px 11px}
#method button,#model button{font-weight:620}
small,.muted,footer{color:var(--soft);font-size:14px}
#summary{display:grid;grid-template-columns:repeat(3,1fr);background:var(--tint);border-radius:9px;padding:12px 16px;gap:18px;margin-top:12px}
#summary p{display:flex;align-items:center;gap:10px;font-size:14px;line-height:1.3}
#summary b{font:normal 26px Georgia,serif;white-space:nowrap;flex-shrink:0}
details{margin:12px 0}
summary{cursor:pointer;font-weight:600}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;background:white;margin:10px 0}
th,td{padding:7px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
th{font-size:14px;color:var(--soft)}
tr.active{background:var(--tint)}
#question{background:var(--ink);color:white;border-radius:10px 10px 0 0;padding:13px 17px}
#question small{color:#bde9d6}
#question h2{margin-top:5px}
#evidence{background:white;border:1px solid var(--line);border-radius:0 0 10px 10px;padding:12px 16px}
#evidence p{margin:4px 0 7px}
mark{color:var(--ink);background:#fae6b4;border-radius:3px;padding:0 2px}
#effect{margin:14px 0 9px}
#comparison{display:grid;grid-template-columns:1fr 1fr;gap:12px}
article{padding:14px 16px;background:white;border:1px solid var(--line);border-radius:10px}
ol{margin:10px 0;padding-left:25px}
li{padding:6px 8px;border-radius:5px}
li.expected{background:var(--tint)}
li+li{margin-top:2px}
li::marker{font-weight:bold;color:var(--soft)}
.removed{color:var(--soft)}
.removed b{display:inline-block;background:#f6ebe3;color:var(--rust);padding:0 5px;font-size:13px;border-radius:3px;margin-right:6px}
pre{font:500 15px/1.4 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:8px 0;border-radius:6px;background:#f3f6f4;padding:10px}
.score{font-weight:640;font-size:14px;justify-content:flex-start;gap:5px 14px}
.good{color:var(--green)}.bad{color:var(--rust)}
#notes article{margin-top:7px}
footer{padding:13px 0 32px;border-top:1px solid var(--line);margin-top:20px}
@media(max-width:880px){h1{font-size:29px}#summary{grid-template-columns:1fr;gap:7px}#summary b{font-size:21px}h2{font-size:20px}.bar{gap:8px}}
@media(max-width:680px){
  header span{font-size:11px;letter-spacing:.7px}header b{font-size:15px}h1{font-size:26px}
  button{padding:6px 5px}#case button{padding:5px 3px}
  #case,#method,#arm{display:grid;grid-template-columns:repeat(6,1fr);width:100%}
  #method{grid-template-columns:repeat(3,1fr)}#arm{grid-template-columns:1fr 1fr}
  #comparison{grid-template-columns:1fr;gap:9px}
  #question,#evidence,article{padding:12px}
  th,td{font-size:12px;padding:6px 3px}table{table-layout:fixed}th:first-child{width:27%}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 07</span></div></header>
<main>
<div class="bar"><h1>Влияет ли порядок правил на ответ?</h1><nav id="model" aria-label="Размер модели"></nav></div>
<p>Меняем местами два правила в одной заметке. Вопрос, факты и номера источников остаются прежними. Показаны только задачи с ответом.</p>
<div class="bar"><nav id="method" aria-label="Подача вопроса"></nav><small id="extent"></small></div>
<p id="explain" class="muted"></p>
<div id="summary" aria-live="polite"></div>
<details><summary>Сравнить способы подачи для выбранной модели</summary>
<table><thead><tr><th>Способ</th><th>Ответов</th><th>Верный текст</th><th>Обе ссылки</th><th>Строгий зачёт</th></tr></thead><tbody id="totals"></tbody></table>
<p class="muted">В таблице каждый порядок учитывается отдельно. «Обе ссылки» допускает лишние номера. Для строгого зачёта нужны верный текст и точный набор ссылок. Совпадающие запросы используют один сохранённый ответ.</p>
</details>
<div class="bar"><h3>Вопрос</h3><nav id="case" aria-label="Вопрос"></nav></div>
<div class="bar"><h3>Версия фактов</h3><nav id="arm" aria-label="Версия фактов"></nav></div>
<div id="question"></div>
<div id="evidence"></div>
<p id="effect" aria-live="polite"></p>
<div id="comparison"><article id="orig"></article><article id="reverse"></article></div>
<details><summary>Остальные заметки в обоих запросах</summary><div id="notes"></div></details>
<footer>Qwen2.5 Instruct · 4-bit · Синтетические примеры. При сравнении текста убираем номера ссылок и игнорируем регистр, пунктуацию и лишние пробелы. Изменение ответа показывает чувствительность к порядку в этой паре.</footer>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),pairs=JSON.parse($('data').textContent);
const labels={direct:'Обычный запрос',repeat:'Повтор вопроса',filter:'Фильтр правил',
  base:'Исходные факты',link:'Другой признак',map:'Обмен ответами в правилах',both:'Обе замены'};
const explanations={
  direct:'Модель видит обе строки справочника, затем вопрос.',
  repeat:'Модель видит вопрос дважды, до и после заметок. Обе строки справочника сохранены.',
  filter:'До вызова модели фильтр ищет единственное правило по совпадению слов с другой заметкой, близкой к вопросу. Если выбор неоднозначен, остаются оба правила.'};
const params=new URLSearchParams(location.hash.slice(1));
const state={case:params.get('case')||'b23',model:params.get('model')||'3B',
             method:params.get('method')||'direct',arm:params.get('arm')||'base'};
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(cls)el.className=cls;
  return el;
}
function pick(key,group,order){
  const field=key==='case'?'id':key,options=new Set(group.map(p=>p[field]));
  const values=order?order.filter(v=>options.has(v)):[...options].sort();
  if(!values.includes(state[key]))state[key]=values[0];
  const bar=$(key),focused=bar.contains(document.activeElement);
  bar.replaceChildren();
  for(const value of values){
    const b=node('button',labels[value]||value);
    b.value=value;
    b.setAttribute('aria-pressed',value===state[key]);
    b.onclick=()=>{state[key]=value;refresh()};
    bar.append(b);
  }
  if(focused)bar.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  return group.filter(p=>p[field]===state[key]);
}
const count=(list,field)=>list.filter(p=>p[field]).length;
const methods=['direct','repeat','filter'];
function overview(model,group){
  $('explain').textContent=explanations[state.method];
  const questions=new Set(group.map(p=>p.id)).size;
  $('extent').textContent='Вопросов — '+questions+' · Пар для сравнения — '+group.length;
  $('summary').replaceChildren();
  function metric(n,label){
    const p=node('p');p.append(node('b',n+' / '+group.length),node('span',label));$('summary').append(p);
  }
  if(state.method==='filter')metric(count(group,'identical'),'пар с одинаковым запросом после фильтра');
  else metric(count(group,'changed'),'пар, в которых изменился текст ответа');
  metric(group.filter(p=>p.orig.match&&p.reverse.match).length,'пар с верным текстом в обоих порядках');
  metric(group.filter(p=>p.orig.joint&&p.reverse.joint).length,'пар с верным текстом и точными ссылками в обоих порядках');
  $('totals').replaceChildren();
  for(const method of methods){
    const rows=model.filter(p=>p.method===method).flatMap(p=>[p.orig,p.reverse]);
    if(!rows.length)continue;
    const tr=node('tr',undefined,method===state.method?'active':'');
    for(const value of [labels[method],rows.length,count(rows,'match'),count(rows,'complete'),count(rows,'joint')])
      tr.append(node('td',value));
    $('totals').append(tr);
  }
}
function highlight(el,text,key){
  const i=text.indexOf(key);
  if(i<0||!key){el.append(text);return}
  el.append(text.slice(0,i),node('mark',key),text.slice(i+key.length));
}
const title=n=>'['+n.rank+'] '+n.title;
function compare(pair,order){
  const card=$(order),row=pair[order],rules=[...pair.rules];
  if(order==='reverse')rules.reverse();
  card.replaceChildren(node('h3',order==='orig'?'Исходный порядок':'Обратный порядок'));
  card.append(node('small','['+pair.gold[1]+'] '+pair.title));
  const list=node('ol');
  for(const rule of rules){
    const li=node('li');
    if(row.selected&&rule!==row.selected){
      li.className='removed';
      li.append(node('b','Исключено'),node('s',rule));
    }else{
      if(rule.includes(pair.key)&&rule.includes(pair.target))li.className='expected';
      highlight(li,rule,pair.key);
    }
    list.append(li);
  }
  card.append(list);
  if(pair.method==='filter'&&row.selected)card.append(node('small','Фильтр передал модели одно правило.'));
  if(!row.selected&&row.slot!=null){
    const label=row.slot?'Ответ совпал со значением из '+row.slot+'-й строки.':'Нет точного совпадения со значением из строки.';
    card.append(node('small',label,'slot'));
  }
  card.append(node('pre',row.raw||'∅'));
  const score=node('div',undefined,'score');
  score.append(node('span',row.match?'Верный ответ':row.refusal?'Отказ':'Текст не совпал с эталоном',row.match?'good':'bad'));
  const missing=pair.gold.filter(n=>!row.refs.includes(n));
  const extra=[...new Set(row.refs.filter(n=>!pair.gold.includes(n)))];
  const ranks=ids=>ids.map(n=>'['+n+']').join(' ');
  if(row.exact)score.append(node('span','Точные ссылки','good'));
  if(missing.length)score.append(node('span','Не хватает '+ranks(missing),'bad'));
  if(extra.length)score.append(node('span','Лишние номера '+ranks(extra),'bad'));
  card.append(score);
}
function inspect(p){
  $('question').replaceChildren(node('small',[p.id,p.model,labels[p.method],labels[p.arm]].join(' · ')),node('h2',p.query));
  const passage=node('p');highlight(passage,p.link.body,p.key);
  $('evidence').replaceChildren(node('strong',title(p.link)),passage,
    node('strong','Эталон — '+p.key+' → '+p.target+'\u00a0['+p.gold.join(']\u00a0[')+']'));
  $('effect').textContent=p.identical
    ?'Фильтр оставил одно и то же правило. В обоих случаях показан результат одного вызова.'
    :p.changed?'После перестановки текст ответа изменился.':'Текст ответа совпал в обоих порядках.';
  if(p.method==='filter'&&!p.orig.selected&&!p.reverse.selected)$('effect').prepend('Фильтр сохранил оба правила. ');
  if(!p.orig.selected&&!p.reverse.selected)$('effect').append(' Нужное правило выделено зелёным.');
  compare(p,'orig');compare(p,'reverse');
  $('notes').replaceChildren();
  for(const n of p.others){
    const item=node('article');item.append(node('strong',title(n)),node('p',n.body));$('notes').append(item);
  }
}
function refresh(){
  const model=pick('model',pairs),group=pick('method',model,methods);
  overview(model,group);
  const sample=pick('case',group);
  inspect(pick('arm',sample,['base','link','map','both'])[0]);
  history.replaceState(null,'','#'+new URLSearchParams(state));
}
refresh();
</script>
</body>
</html>
"""
