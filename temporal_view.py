"""Offline inspection of answer text, applicable versions and citations in Experiment 8."""
import json

SHARED = ('id', 'model', 'arm', 'order', 'context', 'query', 'gold', 'target', 'other')
OBSERVED = ('raw', 'visible', 'refs', 'match', 'exact', 'joint', 'refusal', 'choice', 'blocked')


def comparisons(rows):
    """Show one set of rules, with the actual input ranks and output for each method."""
    groups = {}
    for row in rows:
        key = row['id'], row['model'], row['arm'], row['order']
        method = row['method']
        shared = {k: row[k] for k in SHARED}
        shared['alternative_rank'] = row.get('alternative_rank')
        entry = groups.setdefault(key, shared | dict(methods={}))
        if any(entry[k] != shared[k] for k in shared):
            raise ValueError(f'Inconsistent versions at {key}')
        if method not in ('direct', 'guided', 'gate') or method in entry['methods']:
            raise ValueError(f'Invalid or duplicate method at {key}')
        ranks = [n['rank'] for n in row['context']]
        if len(ranks) != len(set(ranks)) or not set(row['gold']) <= set(ranks):
            raise ValueError(f'Invalid input ranks at {key}')
        if row['visible'] != [r for r in ranks if r in row['visible']]:
            raise ValueError(f'Invalid displayed evidence at {key}')
        if row['blocked'] != (not row['visible']) or (row['blocked'] and
                                                      (method != 'gate' or row['raw'] != 'UNKNOWN')):
            raise ValueError(f'Inconsistent program abstention at {key}')
        entry['methods'][method] = {k: row[k] for k in OBSERVED}
        entry['methods'][method]['trace'] = row.get('trace', [])
    if not groups:
        raise ValueError('No version comparisons')
    return list(groups.values())


def render(rows):
    data = json.dumps(comparisons(rows), separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Срок действия правил · Second Brain</title>
<style>
:root{--ink:#143c34;--soft:#506961;--green:#00654c;--tint:#e4efe8;--line:#cfddd6;--rust:#943c1d}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f7f6f0;color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
main,header>div{width:min(1080px,94%);margin:auto}
header{background:var(--ink);color:white;padding:14px 0}
header b{font-size:17px}
header span{font-size:12px;letter-spacing:1.4px}
header>div,.bar,nav,.tags{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
h1,h2,h3,p{margin:0}
h1,h2{font:normal 35px/1.17 Georgia,serif;letter-spacing:-.45px}
h2{font-size:22px;letter-spacing:0;line-height:1.3}
h3{font-size:16px}
.bar{margin:15px 0 8px}
nav,.tags{justify-content:flex-start;gap:5px}
button{font:inherit;font-size:14px;cursor:pointer;border:1px solid #b4c9be;background:white;color:var(--ink);border-radius:6px;padding:7px 11px;min-height:36px}
nav button[aria-pressed=true]{background:var(--green);border-color:var(--green);color:white}
button:hover,#method button[aria-pressed=true]{border-color:var(--green);box-shadow:0 0 0 1px var(--green)}
:focus-visible{outline:3px solid #a26704;outline-offset:3px}
#case button{font:550 14px ui-monospace,Menlo,monospace;padding:6px 11px}
#model button{font-weight:620}
small,.muted,footer{color:var(--soft);font-size:14px}
#order[hidden]{display:none}
#arm{display:grid;grid-template-columns:repeat(4,1fr)}
@media(min-width:681px){#arm button[value^=mid_]{grid-column:span 2}}
#question{background:var(--ink);color:white;border-radius:10px 10px 0 0;padding:13px 17px}
#question small{color:#bde9d6}
#question h2{margin-top:5px}
#expected{background:var(--tint);border-radius:0 0 10px 10px;padding:10px 17px;font-weight:620}
#method,#notes{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:10px;margin:10px 0}
#method button,article{display:block;text-align:left;padding:13px 15px;background:white;border:1px solid var(--line);border-radius:10px}
#method button[aria-pressed=true]{background:#f5fcf8}
#method button:only-child{grid-column:1/-1}
#method strong{font-size:16px}
#method span,#method small{display:block;margin-top:3px}
#method code{display:block;margin:7px 0;font:500 15px/1.4 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:6px;background:#f0f4f1;padding:9px}
.good,.bad{font-size:14px;font-weight:600}
.good{color:var(--green)}.bad{color:var(--rust)}
#notes{grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}
#notes p{white-space:pre-wrap;margin-top:6px}
.eligible{border-color:#83b59c;background:#f6fcf8}
.tags{margin-bottom:6px}
.tags b{font-size:13px;background:#eaf0ed;padding:2px 7px;border-radius:4px}
.tags .ok{background:#d5ecdd;color:#00533d}
.tags .flag{background:#faeadf;color:#813216}
details{padding:12px 0;border-top:1px solid var(--line)}
summary{cursor:pointer;font-weight:600}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;background:white;margin:10px 0}
th,td{padding:7px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
th{font-size:14px;color:var(--soft)}
tr.active{background:var(--tint)}
footer{padding:13px 0 32px;border-top:1px solid var(--line);margin-top:16px}
@media(max-width:860px){h1{font-size:28px}h2{font-size:20px}.bar{gap:8px}#method{grid-template-columns:repeat(3,1fr)}}
@media(max-width:680px){
  header span{font-size:11px;letter-spacing:.7px}header b{font-size:15px}h1{font-size:26px}
  button{padding:6px 5px}#case button{padding:5px 3px}
  #case{display:grid;grid-template-columns:repeat(6,1fr);width:100%}
  #arm{grid-template-columns:repeat(2,1fr)}
  #method,#notes{grid-template-columns:1fr;gap:8px}
  #method button,#question,#expected,article{padding:11px 12px}
  th,td{font-size:12px;padding:6px 3px}table{table-layout:fixed}th:first-child{width:30%}
}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 08</span></div></header>
<main>
<div class="bar"><h1>Какое правило действует на дату вопроса?</h1><nav id="model" aria-label="Размер модели"></nav></div>
<p>Сравните версии до и после смены правила. Если подходящей версии нет или правила противоречат друг другу, ожидаем UNKNOWN без ссылок.</p>
<div class="bar"><h3>Вопрос</h3><nav id="case" aria-label="Номер вопроса"></nav></div>
<div class="bar"><h3>Условия</h3><nav id="order" aria-label="Порядок версий"></nav></div>
<nav id="arm" aria-label="Вариант проверки"></nav>
<p class="bar muted" id="scenario"></p>
<div id="question"></div><p id="expected"></p>
<div class="bar"><h3>Ответы</h3><small id="methodTip">Выберите способ, чтобы увидеть его источники ниже.</small></div>
<div id="method" role="group" aria-label="Способ обработки" aria-live="polite"></div>
<div class="bar"><h3 id="sourceHeading">Источники</h3><small id="viewed"></small></div>
<p id="why" class="muted"></p>
<div id="notes"></div>
<details open><summary id="totalLabel">Результаты на всех вопросах</summary>
<table><thead><tr id="columns"></tr></thead><tbody id="totals"></tbody></table>
<p class="muted" id="limits"></p></details>
<details id="aggregate" open><summary>Что меняется, если дата не указана в тексте правила?</summary>
<p class="muted">Слева сравниваем выбор значения на границах сроков, 30 июня и 1 июля. Справа проверяем 17 марта и 17 октября. Эти даты лежат внутри тех же сроков. Зачёт требует четырёх верных ответов на вопрос, по два порядка на каждую дату. В последних двух столбцах для марта и октября требуем точный текст, а затем ещё и верную ссылку.</p>
<table><thead><tr><th>Способ</th><th>Границы<br>Выбор</th><th>Внутри<br>Выбор</th><th>Внутри<br>Текст</th><th>Внутри<br>Текст и ссылка</th></tr></thead><tbody id="dates"></tbody></table>
<h3>Смена статуса и даты на границе сроков</h3>
<p class="muted">На каждый вопрос приходится по четыре ответа в каждой проверке. Меняем статус или дату с 30 июня на 1 июля, показываем версии в обоих порядках. Засчитываем вопрос, если каждый из четырёх ответов совпал со своим эталоном. В столбцах «со ссылкой» должны также совпасть все четыре ссылки.</p>
<table><thead><tr><th>Способ</th><th>Статус</th><th>Статус со ссылкой</th><th>Дата</th><th>Дата со ссылкой</th></tr></thead><tbody id="core"></tbody></table>
<p class="muted">Если программа выбирает одну и ту же версию в обоих порядках, используется один сохранённый ответ. Это проверка всей системы.</p></details>
<footer>Qwen2.5 Instruct · 4-bit · Синтетические примеры. В строгой оценке сравниваем краткий текст без номеров ссылок, игнорируя регистр, пунктуацию и лишние пробелы. Сокращённый ответ или полное предложение могут не совпасть с эталоном.</footer>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),rows=JSON.parse($('data').textContent);
const scenarios={
  now:['Текущее правило','Одна версия действует, вторую отменили.'],
  swap:['Смена статусов','Обе версии сохранили свои значения. Поменялись только статусы.'],
  before:['30 июня','Последний день действия предыдущего правила.'],
  after:['1 июля','Первый день действия нового правила.'],
  edited:['Правка архива','Старая версия отредактирована позже. Дата правки не продлевает срок действия.'],
  original:['Исходный поиск','Пять заметок из сохранённой выдачи Hybrid. Выбор опирается на формулировки в тексте.'],
  no_current:['Убрали действующее','Дополнительная проверка. Из выдачи Hybrid убрали действующую версию. Остались отменённое правило и три другие заметки с исходными номерами.'],
  no_retired:['Убрали отменённое','Дополнительная проверка. Из выдачи Hybrid убрали отменённую версию. Остались действующее правило и три другие заметки с исходными номерами.'],
  retired:['Только отменённое','Единственное найденное правило отменено. Актуального значения нет.'],
  future:['Только будущее','Единственная версия ещё не вступила в силу.'],
  gap:['Разрыв в сроках','Срок одного правила истёк, а второе вступит в силу позже.'],
  overlap:['Сроки пересекаются','На дату вопроса действуют два разных правила. Нет основания выбрать одно.'],
  mid_before:['17 марта','Дополнительная проверка. Дата внутри срока действия предыдущей версии. В тексте правил такой даты нет.'],
  mid_after:['17 октября','Дополнительная проверка. Дата внутри срока действия новой версии. В тексте правил такой даты нет.']};
const methods={direct:'Обычный запрос',guided:'Инструкция о сроках',gate:'Проверка программой'};
const labels={orig:'Исходный порядок',reverse:'Обратный порядок'};
const choices={right:'Упомянуто нужное значение',other:'Упомянуто другое значение',unknown:'Ответ UNKNOWN',
               both:'Найдены оба значения',unclassified:'Вариант не распознан'};
const params=new URLSearchParams(location.hash.slice(1));
const state={case:params.get('case')||'b16',model:params.get('model')||'3B',arm:params.get('arm')||'after',
             order:params.get('order')||'orig',method:params.get('method')||'direct'};
function node(tag,text,cls){
  const e=document.createElement(tag);
  if(text!==undefined)e.textContent=text;
  if(cls)e.className=cls;
  return e;
}
const ranks=ids=>ids.map(v=>'['+v+']').join(' ');
function buttons(key,values,render){
  const root=$(key),focused=root.contains(document.activeElement);
  if(!values.includes(state[key]))state[key]=values[0];
  root.replaceChildren();
  for(const v of values){
    const b=node('button');b.value=v;
    b.setAttribute('aria-pressed',v===state[key]);
    b.onclick=()=>{state[key]=v;refresh()};
    render(b,v);root.append(b);
  }
  if(focused)root.querySelector('[aria-pressed=true]').focus({preventScroll:true});
}
function pick(key,list,order){
  const field=key==='case'?'id':key,available=new Set(list.map(r=>r[field]));
  const values=order?order.filter(v=>available.has(v)):[...available].sort();
  buttons(key,values,(button,v)=>button.textContent=key==='arm'?scenarios[v][0]:labels[v]||v);
  return list.filter(r=>r[field]===state[key]);
}
function status(row,n){
  const arm=row.arm.replace(/^mid_/,'');
  if(row.gold.includes(n.rank))return ['before','after','edited'].includes(arm)?'Действует на эту дату':'Действует сейчас';
  if(['original','no_current','no_retired'].includes(arm))return n.rank===row.alternative_rank?'Отменено':'Вне эталона';
  if(arm==='overlap')return 'Действует, есть конфликт';
  if(arm==='gap')return 'Вне срока действия';
  if(arm==='before'||arm==='future')return 'Ещё не действует';
  if(arm==='after'||arm==='edited')return 'Срок истёк';
  return 'Отменено';
}
function evidence(row){
  const r=row.methods[state.method];
  $('sourceHeading').textContent='Источники · '+methods[state.method];
  $('viewed').textContent=r.blocked?'Программа отказалась до вызова модели.':
    'Модель видела '+ranks(r.visible)+(r.refs.length?' · В ответе '+ranks(r.refs):' · Без ссылок');
  $('why').textContent={
    direct:'В исходной инструкции предложено предпочитать действующие правила отменённым.',
    guided:'Уточнённая инструкция требует проверять срок действия на дату вопроса, игнорировать дату правки и отказаться при конфликте.',
    gate:'Программа проверяет статус или срок действия до генерации. Если подходит ровно одна версия, модель получает только её. Иначе программа возвращает UNKNOWN.'
  }[state.method];
  if(r.trace.length)$('why').append(' Отдельная проверка нашла текст ответа в правиле '+ranks(r.trace)+'. Эта системная отметка не учитывается как ссылка модели.');
  $('notes').replaceChildren();
  for(const n of row.context){
    const expected=row.gold.includes(n.rank),cited=r.refs.includes(n.rank),visible=r.visible.includes(n.rank);
    const card=node('article',undefined,expected?'eligible':'');
    const tags=node('div',undefined,'tags');
    tags.append(node('b',status(row,n),expected?'ok':''));
    if(!visible)tags.append(node('b','Не передано модели'));
    if(cited)tags.append(node('b','Есть ссылка',expected&&visible?'ok':'flag'));
    card.append(tags,node('strong',ranks([n.rank])+' '+n.title),node('p',n.body));
    $('notes').append(card);
  }
}
function outputs(row){
  $('scenario').textContent=scenarios[row.arm][1];
  $('question').replaceChildren(node('small',[row.id,row.model,scenarios[row.arm][0]].join(' · ')),node('h2',row.query));
  $('expected').textContent=row.gold.length?'Эталон — '+row.target+' '+ranks(row.gold):'Эталон — UNKNOWN без ссылки';
  if(row.other){
    const tag=row.arm==='no_retired'?'Убрали из выдачи':row.arm==='no_current'?'Отменённое значение':'Другая версия';
    $('expected').append(' · '+tag+' — '+row.other);
  }
  buttons('method',Object.keys(methods).filter(m=>row.methods[m]),(b,m)=>{
    const r=row.methods[m],answerable=row.gold.length>0;
    b.append(node('strong',methods[m]),node('code',r.raw||'∅'));
    if(r.blocked)b.append(node('small','Отказ программы, без вызова модели'));
    else if(answerable)b.append(node('small',choices[r.choice]));
    else b.append(node('small',r.refusal?'Отказ модели':r.refs.length?'Ответ со ссылкой':'Нет отказа'));
    if(answerable){
      b.append(node('span',r.match?'Текст совпал':'Текст не совпал',r.match?'good':'bad'));
      const wrong=r.refs.filter(n=>!row.gold.includes(n));
      const msg=r.exact?'Ссылка совпала':!r.refs.length?'Нет ссылки':
        row.gold.some(n=>!r.refs.includes(n))?'Нужна ссылка '+ranks(row.gold):'Лишние ссылки '+ranks(wrong);
      b.append(node('span',msg,r.exact?'good':'bad'));
    }else b.append(node('span',r.refusal?'Верный отказ':'Ожидался UNKNOWN без ссылки',r.refusal?'good':'bad'));
    const unseen=r.refs.filter(n=>!r.visible.includes(n));
    if(unseen.length)b.append(node('span','Ссылка вне выдачи '+ranks(unseen),'bad'));
  });
  evidence(row);
}
function overview(list){
  const answerable=list[0].gold.length>0;
  $('totalLabel').textContent=scenarios[state.arm][0]+' · Все вопросы'+(list.some(r=>r.order==='reverse')?' в обоих порядках':'');
  $('columns').replaceChildren(...(answerable?['Способ','Всего','Выбор','Текст','Текст и ссылка']:
    ['Способ','Всего','Отказ без ссылки','Из них без вызова модели']).map(v=>node('th',v)));
  $('totals').replaceChildren();
  for(const m of Object.keys(methods)){
    const samples=list.map(r=>r.methods[m]).filter(Boolean);
    if(!samples.length)continue;
    const tr=node('tr',undefined,m===state.method?'active':'');
    const scores=answerable?[samples.filter(r=>r.choice==='right').length,samples.filter(r=>r.match).length,
      samples.filter(r=>r.joint).length]:[samples.filter(r=>r.refusal).length,samples.filter(r=>r.blocked).length];
    for(const v of [methods[m],samples.length,...scores])tr.append(node('td',v));
    $('totals').append(tr);
  }
  $('limits').textContent=answerable?
    '«Выбор» учитывает упоминание только нужного варианта и распознаёт числа словами или цифрами. Это дополнительная проверка. «Текст» требует точного совпадения с эталоном. Каждый порядок считается отдельно. Для одинаковых запросов используется один результат.':
    'Засчитываем отказ при ответе UNKNOWN без ссылки. Программный отказ учитывается отдельно от решения модели.';
}
function contrasts(model){
  const status=['now','swap'],boundary=['before','after'],inside=['mid_before','mid_after'];
  const value=r=>r.choice==='right',text=r=>r.match,joint=r=>r.joint;
  const tables={
    core:[[status,text],[status,joint],[boundary,text],[boundary,joint]],
    dates:[[boundary,value],[inside,value],[inside,text],[inside,joint]]
  };
  for(const [id,columns] of Object.entries(tables)){
    $(id).replaceChildren();
    for(const m of Object.keys(methods)){
      const tr=node('tr',undefined,m===state.method?'active':'');
      tr.append(node('td',methods[m]));
      for(const [arms,pass] of columns){
        const groups=new Map();
        for(const r of model){
          if(!arms.includes(r.arm)||!r.methods[m])continue;
          if(!groups.has(r.id))groups.set(r.id,[]);
          groups.get(r.id).push(r.methods[m]);
        }
        const sets=[...groups.values()].filter(g=>g.length===4);
        const passed=sets.filter(g=>g.every(pass)).length;
        tr.append(node('td',sets.length?passed+' / '+sets.length:'—'));
      }
      $(id).append(tr);
    }
  }
}
function refresh(){
  const model=pick('model',rows),example=pick('case',model),arm=pick('arm',example,Object.keys(scenarios));
  const row=pick('order',arm,['orig','reverse'])[0];
  $('order').hidden=arm.length===1;
  outputs(row);
  overview(model.filter(r=>r.arm===state.arm));
  contrasts(model);
  history.replaceState(null,'','#'+new URLSearchParams(state));
}
refresh();
</script>
</body>
</html>
"""
