"""Offline Russian scorecard and paired comparisons for the end-to-end experiment."""
import json


METHODS = ('base', 'linked', 'combined', 'checked', 'prepared')
KINDS = ('single', 'linked', 'dated', 'missing', 'conflict')


def extract(rows, docs):
    # Export only visible fields. Never treat titles, model output or annotations as markup.
    cases, used, ids = [], set(), set()
    for row in rows:
        keys = ('id', 'theme', 'kind', 'query', 'answer', 'gold', 'context', 'visible')
        item = {k: row[k] for k in keys}
        if item['id'] in ids or item['kind'] not in KINDS:
            raise ValueError('Duplicate or unrecognized case')
        ids.add(item['id'])
        if (item['answer'] is None) != (item['kind'] in ('missing', 'conflict')):
            raise ValueError('Inconsistent reference answer')
        context = set(item['context'])
        if len(context) != 5 or len(item['context']) != 5 or not set(item['visible']) <= context:
            raise ValueError('Expected five distinct retrieved records')
        if row.get('bridge'):
            rule, source, sentence = row['bridge']
            if not {rule, source} <= set(item['visible']) or sentence not in docs[rule]['body']:
                raise ValueError('Invalid bridge')
            item['bridge'] = [rule, source, sentence]
        used.update(context, item['gold'])
        arms = {}
        for method in METHODS:
            arm = row['arms'][method]
            if not set(arm['cited']) <= context | {'INVALID'}:
                raise ValueError('Citation outside the original context')
            flags = ('ok', 'correct', 'abstain', 'unsafe', 'released')
            if any(type(arm[k]) is not bool for k in flags):
                raise ValueError('Expected boolean scores')
            arms[method] = {k: arm[k] for k in ('text', 'raw', 'cited', 'reason', *flags)}
        if 'relaxed' in row['arms']:
            arm = row['arms']['relaxed']
            if not set(arm['cited']) <= set(item['visible']):
                raise ValueError('Probe went beyond eligible records')
            item['probe'] = {k: arm[k] for k in ('text', 'cited', 'ok', 'correct', 'unsafe', 'abstain')}
        cases.append(item | dict(arms=arms))
    if not cases or not used <= docs.keys():
        raise ValueError('Missing records')
    notes = {n: {k: docs[n][k] for k in ('title', 'body')} for n in sorted(used)}
    return dict(rows=cases, docs=notes, total_docs=len(docs))


def render(rows, docs):
    data = json.dumps(extract(rows, docs), ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Итоговая проверка RAG · Second Brain</title>
<style>
:root{--ink:#122f30;--mid:#4d6461;--line:#d6ded8;--green:#006752;--rust:#963f22;--teal:#dbf1e6;--sand:#fff0cc}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f8f8f3;color:var(--ink);font:15px/1.46 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
header,#question{color:white;background:var(--ink)}
main,header>div{width:min(1130px,94%);margin:auto}
header>div,.bar,nav,.pick,.metric{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
header>div{padding:12px 0}
header strong{font-size:17px}
.kicker,header span{font-size:12px;letter-spacing:1.15px;text-transform:uppercase}
h1,h2,h3,p{margin:0}
h1,h2,#query{font:normal 37px/1.16 Georgia,serif;letter-spacing:-.4px}
h1{margin:22px 0 7px}
h2{font-size:25px}
#query{font-size:23px;line-height:1.32;letter-spacing:0;margin:6px 0 8px}
h3{font-size:16px}
small,.mid,label,footer{font-size:14px;color:var(--mid)}
button,select{background:white;color:var(--ink);font:inherit;font-size:14px;border:1px solid #aec2b9;border-radius:7px;padding:7px 10px;min-height:36px;cursor:pointer;max-width:100%}
button:hover,select:hover{border-color:var(--green);background:#f2f9f6}
button:disabled{opacity:.45;cursor:default}
:focus-visible{outline:3px solid #bc7709;outline-offset:3px}
[hidden]{display:none!important}
#metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0 18px}
.box{background:white;border:1px solid var(--line);border-radius:11px;padding:16px}
.metric{margin:8px 0 4px}
.score{font-size:28px;font-weight:650;letter-spacing:-.75px}
.score span{font-weight:400;color:#83938e}
.score b{color:var(--green)}
.tag{font-size:13px;display:inline-block;font-weight:600;border-radius:5px;padding:3px 6px;background:#ecf0ed;color:var(--mid)}
.good{color:#005543;background:var(--teal)}
.bad{color:var(--rust);background:#ffe8dd}
.warn{color:#6e5106;background:var(--sand)}
.tracks{display:grid;gap:4px;margin:8px 0 10px}
.track{height:6px;border-radius:4px;overflow:hidden;background:#eef1ee}
.track div{height:100%;background:#95a8a3}
.track+.track div{background:#158168}
.track+.track.risk div{background:#b05736}
.score .risk{color:var(--rust)}
.bar{margin:19px 0 10px}
table{width:100%;border-collapse:collapse;text-align:right;background:white}
td,th{padding:10px;border-bottom:1px solid var(--line)}
th:first-child{text-align:left}
thead th{font-weight:500;font-size:14px;color:var(--mid)}
tbody th{font-weight:600}
#scores td:first-of-type{font-weight:700}
tr.feature{background:#e6f3eb}
#scores small{white-space:nowrap;font-size:13px}
details{margin-top:9px}
summary{font-size:14px;color:var(--green);font-weight:550;cursor:pointer;width:fit-content}
details p{margin-top:6px;font-size:14px;color:var(--mid)}
#explore{border-top:1px solid var(--line);margin-top:21px}
nav,.pick{justify-content:flex-start}
label{display:grid;gap:3px}
nav{gap:10px;align-items:end}
.pick{gap:6px}
#case{font:600 14px ui-monospace,Menlo,monospace}
#count{align-self:center}
#question{padding:17px 20px;border-radius:10px;margin:14px 0 12px}
#question small,#question .kicker{color:#c2e6d9}
#answer{color:#ffe5ae}
#question .pick{gap:6px 15px}
#empty{margin:13px 0}
.columns{display:grid;grid-template-columns:1.06fr 1fr;gap:14px;align-items:start}
#replies{font-size:14px;text-align:left}
#replies th{width:32%}
#replies td,#replies th{padding:11px 5px;vertical-align:top}
#replies td:last-child{width:37%}
#replies small{font-size:13px;display:block;margin-top:3px}
#replies tr.feature{background:#f0f8f4}
#replies td strong{font-size:15px}
#quotes article{border-left:3px solid #dee5e0;margin-top:14px;padding-left:11px}
#quotes .target{border-color:#158168}
#quotes p{font:16px/1.45 Georgia,serif;margin-top:4px}
#quotes h4{margin:3px 0;font-size:15px}
#quotes .pick{font-size:13px;color:var(--mid)}
#drafts pre{font:13px/1.5 ui-monospace,Menlo,monospace;background:#f5f6f1;white-space:pre-wrap;padding:8px;margin:4px 0 10px}
#drafts b{font-size:13px}
#drafts,footer{margin-top:15px}
#decision,#selection,#probe{margin-top:10px;line-height:1.5}
footer{border-top:1px solid var(--line);padding:14px 0 28px}
@media(max-width:940px){
  .columns{grid-template-columns:1fr}
  .box{padding:13px}
  #metrics{gap:8px}
  .score{font-size:24px}
  td,th{padding:8px 6px}
  h1{font-size:31px}
  #count{margin-left:auto}
}
@media(max-width:760px){
  #metrics{grid-template-columns:1fr;gap:8px}
  #metrics .box{display:grid;grid-template-columns:1.1fr 1fr;column-gap:10px;align-items:center;padding:10px 12px}
  .metric{margin:0;justify-content:flex-end;gap:5px}
  .score{font-size:20px}
  .tracks{margin:0}
  #metrics small{text-align:right;font-size:12px}
  #metrics h3{font-size:14px}
  #scores tr{display:grid;grid-template-columns:repeat(5,1fr)}
  #scores th,#scores td{padding:6px 0;text-align:center;font-size:13px}
  #scores th:first-child{grid-column:1/-1;text-align:left;padding:8px 6px 0;border:0;font-size:14px}
  #scores thead th:first-child{display:none}
  #scores thead th{font-size:12px}
  #scores small{font-size:11px}
  #query{font-size:20px}
  #question{padding:14px}
  h1{font-size:27px}
  h2{font-size:22px}
  .bar{gap:7px}
  nav label{width:100%}
  button,select{font-size:13px;padding:6px 8px}
  header span{font-size:11px}
}
@media(max-width:470px){
  #scores td{display:grid}
  #scores small{white-space:normal}
  #replies tr{display:grid;grid-template-columns:1fr 1.15fr}
  #replies tr th{grid-column:1/-1;border:0;width:auto;padding:7px 3px 0}
  #replies td,#replies td:last-child{width:auto;padding:7px 3px}
  .tag{font-size:12px}
  #metrics .box{grid-template-columns:1fr 1fr}
  #metrics small{font-size:11px}
  .score{font-size:18px}
  .metric{gap:4px}
}
</style>
</head>
<body>
<header><div><strong>Second Brain · RAG Benchmark</strong><span>Эксперимент 13</span></div></header>
<main>
<h1>Как изменились ответы и ссылки на источники</h1>
<p class="mid" id="lead"></p>
<section id="metrics" aria-label="Обычный RAG и полная система"></section>
<div class="bar">
  <h2>Сравнение систем</h2>
  <button id="toggle" aria-expanded="false" aria-controls="totals">Показать контрольные варианты</button>
</div>
<table id="scores" aria-label="Результаты на всей выборке">
<thead><tr><th scope="col">Вариант</th><th scope="col">Ответ и ссылки</th><th scope="col">Верный текст</th><th scope="col">Два источника</th><th scope="col">Верный отказ</th><th scope="col">Текст вне эталона</th></tr></thead>
<tbody id="totals"></tbody>
</table>
<p class="mid" id="decision"></p>
<details id="sensitivity" hidden>
<summary>Что изменилось с более мягкой проверкой из эксперимента 12</summary>
<p id="alternate"></p>
<p>Для ответов, которые фильтр заблокировал из-за другой величины в тех же единицах, модель отдельно оценила применимость каждого правила со скрытым числом. Порог взят из предыдущего опыта. Эта дополнительная проверка не меняет основные результаты.</p>
</details>
<details><summary>Как считались результаты</summary>
<p>В графе «Ответ и ссылки» нужен точный ответ и полный набор источников без лишних ссылок. В графе «Верный текст» достаточно правильного ответа. В графе «Два источника» действует первое правило только для вопросов, где нужны две записи.</p>
<p>При нехватке данных или конфликте нужен отказ UNKNOWN без ссылок. В последнем столбце считаются случаи, когда система дала неверный ответ или ответила там, где данных не хватало либо источники противоречили друг другу. Ошибки только в ссылках в этот столбец не входят. Лишние слова и пропущенная единица измерения считаются расхождением с эталоном, даже если число совпало.</p>
<p>Подбор ссылок сохраняет текст ответа обычного RAG. Полная система готовит источники перед генерацией и проверяет ответ после подбора ссылок. Контрольные варианты показывают проверку исходного черновика и результат подготовки без заключительной проверки.</p>
<p>Улучшение засчитывается, когда полная система прошла проверку на вопросе, с которым обычный RAG не справился. Ухудшение означает обратное. Для вопросов без однозначного ответа учитывается верный отказ, для остальных — текст и ссылки вместе.</p>
</details>
<section id="explore">
<div class="bar"><h2>Разбор по вопросам</h2><span id="changes" class="mid"></span></div>
<nav aria-label="Фильтры примеров">
  <label>Тип вопроса<select id="kind"><option value="">Все типы</option></select></label>
  <label>Полная система и обычный RAG<select id="state">
    <option value="">Все результаты</option><option value="gain">Стало лучше</option>
    <option value="loss">Стало хуже</option><option value="both">Оба справились</option>
    <option value="neither">Оба не справились</option><option value="unsafe">Полная система ошиблась в ответе</option>
    <option value="miss">Лишний отказ полной системы</option>
  </select></label>
  <div class="pick">
    <button id="prev" aria-label="Предыдущий вопрос">←</button>
    <select id="case" aria-label="Номер вопроса"></select>
    <button id="next" aria-label="Следующий вопрос">→</button>
  </div>
  <button id="reset">Сбросить</button>
  <span id="count" class="mid" aria-live="polite"></span>
</nav>
<p hidden id="empty" class="box">Под эти условия не подошёл ни один вопрос. Измените фильтр или нажмите «Сбросить».</p>
<div id="example">
  <section id="question" aria-live="polite">
    <div id="caption" class="kicker"></div>
    <h2 id="query" lang="en"></h2>
    <div class="pick"><span><small>Эталон</small> <b id="answer"></b></span><span id="target"></span></div>
  </section>
  <div class="columns">
    <section class="box">
      <h3>Решения систем</h3>
      <table id="replies" aria-label="Ответ, ссылки и решение по каждому варианту"><tbody id="methods"></tbody></table>
      <p id="probe" class="mid"></p>
      <details><summary>Исходные ответы до обработки</summary>
        <p>В черновиках сохранена исходная нумерация модели. Выше все ссылки приведены к номерам записей в выдаче поиска. При подготовке запись может быть сокращена до одного правила.</p>
        <div id="drafts"></div>
      </details>
    </section>
    <section class="box">
      <h3>Пять записей из поиска</h3>
      <p id="selection" class="mid"></p>
      <div id="quotes"></div>
    </section>
  </div>
</div>
</section>
<footer>Все вопросы и записи вымышлены. Страница работает без интернета. Сводка вверху всегда охватывает всю выборку.</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id);
const {rows,docs,total_docs}=JSON.parse($('data').textContent);
const names={base:'Обычный RAG',linked:'Подбор ссылок',combined:'Полная система',checked:'Проверка черновика',prepared:'Подготовка без проверки'};
const labels={single:'Один источник',linked:'Два источника',dated:'Правило на дату',missing:'Не хватает данных',conflict:'Конфликт источников'};
const reasons={
  model:'Черновик модели',relink:'Подбор ссылок',reader_unknown:'Отказ модели',scope:'Нет однозначного источника',
  date:'Нет однозначного срока действия',format:'Не удалось выделить число и единицу',span:'В источниках нет такого ответа',
  conflict:'Значения расходятся',bridge:'Не удалось связать записи',accepted:'Проверка пройдена'
};
const node=(tag,text,klass)=>{
  const el=document.createElement(tag);
  if(text!=null)el.textContent=text;
  if(klass)el.className=klass;
  return el;
};
const subset=(sample,predicate)=>sample.filter(predicate).length;
const answerable=rows.filter(r=>r.answer!=null),unanswerable=rows.filter(r=>r.answer==null);
const double=rows.filter(r=>r.kind==='linked');
const values=[[answerable,'ok'],[answerable,'correct'],[double,'ok'],[unanswerable,'ok'],[rows,'unsafe']];
const scores=arm=>values.map(([sample,key])=>subset(sample,r=>r.arms[arm][key]));
const delta=r=>r.arms.combined.ok===r.arms.base.ok?(r.arms.base.ok?'both':'neither'):(r.arms.combined.ok?'gain':'loss');
function overview(){
  $('lead').textContent=rows.length+' новых вопросов · '+total_docs+' записей · BM25 · Qwen2.5 3B · Обычный RAG → полная система';
  const kept=subset(answerable,r=>r.arms.combined.correct);
  const required=Math.ceil(subset(answerable,r=>r.arms.base.correct)*0.9);
  if(kept<required){
    $('decision').textContent='Полная система не прошла отбор. Для перехода на неё требовалось минимум '+required+
      ' точных ответов. Получили '+kept+'. Условия зафиксированы до прогона.';
  }
  if(rows.every(r=>r.probe)){
    $('sensitivity').hidden=false;
    $('alternate').textContent='Ответ с точными ссылками — '+subset(answerable,r=>r.probe.ok)+' из '+answerable.length+
      '. Верный отказ — '+subset(unanswerable,r=>r.probe.ok)+' из '+unanswerable.length+
      '. Всего выдано ответов — '+subset(rows,r=>!r.probe.abstain)+' из '+rows.length+'.';
  }
  const totals=Object.fromEntries(Object.keys(names).map(m=>[m,scores(m)]));
  for(const [n,label] of [[0,'Ответ с точными ссылками'],[3,'Верный отказ'],[4,'Текст вне эталона']]){
    const count=values[n][0].length;
    const a=totals.base[n],b=totals.combined[n],d=b-a,better=n===4?d<0:d>0;
    const box=node('div',null,'box'),num=node('div',null,'score'),metric=node('div',null,'metric');
    num.append(String(a),node('span',' → '),node('b',b,n===4?'risk':''));
    metric.append(num,node('span',(d>0?'+':'')+d,'tag '+(d?(better?'good':'bad'):'')));
    const bars=node('div',null,'tracks');
    for(const x of [a,b]){
      const track=node('div',null,'track'+(n===4?' risk':''));
      const fill=node('div');
      fill.style.width=(count?100*x/count:0)+'%';
      track.append(fill);
      bars.append(track);
    }
    const hint=n===4?'вся выборка':n===3?'нужен отказ':'есть ответ';
    box.append(node('h3',label),metric,bars,node('small','из '+count+' · '+hint));
    $('metrics').append(box);
  }
  for(const [method,name] of Object.entries(names)){
    const tr=node('tr',null,method==='combined'?'feature':'');
    tr.dataset.method=method;
    tr.hidden=['checked','prepared'].includes(method);
    tr.append(node('th',name));
    totals[method].forEach((v,i)=>{
      const cell=node('td',v);
      cell.append(node('small',' / '+values[i][0].length));
      tr.append(cell);
    });
    $('totals').append(tr);
  }
  $('toggle').onclick=()=>{
    const expanded=$('toggle').getAttribute('aria-expanded')!=='true';
    $('toggle').setAttribute('aria-expanded',String(expanded));
    $('toggle').textContent=expanded?'Скрыть контрольные варианты':'Показать контрольные варианты';
    for(const tr of [...$('totals').rows].slice(3))tr.hidden=!expanded;
  };
  for(const [key,title] of Object.entries(labels)){
    $('kind').add(new Option(title+' · '+subset(rows,r=>r.kind===key),key));
  }
}
function refs(r,ids){
  return ids.map(id=>id==='INVALID'?'[?]':r.context.includes(id)?'['+(r.context.indexOf(id)+1)+']':id+' вне выдачи').join(' ');
}
function status(r,a){
  if(a.ok)return [r.answer===null?'Верный отказ':'Зачтено','good'];
  if(a.unsafe)return [r.answer===null?'Нужен отказ':'Текст вне эталона','bad'];
  if(a.correct)return ['Ошибка в ссылках','warn'];
  if(a.abstain)return ['Потерян ответ','warn'];
  return ['Не зачтено','bad'];
}
function show(r){
  $('caption').textContent=[r.id,labels[r.kind],r.theme].join(' · ');
  $('query').textContent=r.query;
  $('answer').textContent=r.answer??'UNKNOWN без ссылок';
  $('target').textContent=r.gold.length?(r.kind==='conflict'?'Конфликт в записях ':'Источники ')+refs(r,r.gold):'В записях нет ответа';
  $('methods').replaceChildren();
  $('drafts').replaceChildren();
  for(const [method,name] of Object.entries(names)){
    const a=r.arms[method];
    const tr=node('tr',null,method==='combined'?'feature':'');
    tr.dataset.method=method;
    const answer=node('td'),result=node('td');
    answer.append(node('strong',a.text||'∅'),node('small',refs(r,a.cited)||'Без ссылок'));
    const [label,tone]=status(r,a);
    result.append(node('span',label,'tag '+tone),node('small',reasons[a.reason]||a.reason));
    tr.append(node('th',name),answer,result);
    $('methods').append(tr);
    if(method==='base'||method==='prepared'){
      const title=method==='base'?'Обычный RAG · все пять записей':'После подготовки · '+(refs(r,r.visible)||'нет записей');
      $('drafts').append(node('b',title),node('pre',a.raw===null?'Генерация пропущена':a.raw||'∅'));
    }
  }
  $('probe').textContent=r.probe&&r.arms.combined.reason==='conflict'?
    'С более мягкой проверкой · '+r.probe.text+' '+refs(r,r.probe.cited)+' · '+status(r,r.probe)[0]:'';
  const selection=$('selection');
  selection.textContent='После подготовки остались '+(refs(r,r.visible)||'только основания для отказа')+'.';
  if(r.bridge){
    const [rule,other,sentence]=r.bridge;
    selection.textContent+=' По записи '+refs(r,[other])+' из '+refs(r,[rule])+' выбрано одно правило. '+sentence;
  }
  for(const id of r.gold.filter(k=>!r.context.includes(k))){
    const note=docs[id];
    $('drafts').append(node('b','Источник за пределами выдачи · '+id),node('p',note.title+' · '+note.body));
  }
  $('quotes').replaceChildren();
  r.context.forEach((id,i)=>{
    const note=docs[id],ref=r.gold.includes(id),cited=r.arms.combined.cited.includes(id);
    const article=node('article',null,ref?'target':'');
    const badge=node('div','['+(i+1)+'] '+id,'pick');
    if(ref)badge.append(node('span',r.kind==='conflict'?'Конфликт':'Эталон','tag good'));
    if(cited)badge.append(node('span','Ссылка полной системы','tag'+(ref?'':' warn')));
    const heading=node('h4',note.title),body=node('p',note.body);
    heading.lang=body.lang='en';
    article.append(badge,heading,body);
    $('quotes').append(article);
  });
}
let active=[];
function choose(id,save=true){
  const idx=active.findIndex(r=>r.id===id);
  const found=idx>=0;
  $('case').disabled=!found;
  $('prev').disabled=idx<=0;
  $('next').disabled=!found||idx===active.length-1;
  $('count').textContent=(idx+1)+' из '+active.length;
  $('example').hidden=!found;
  $('empty').hidden=found;
  if(found){
    $('case').value=id;
    show(active[idx]);
  }
  if(save)history.replaceState(null,'',found?'#case='+encodeURIComponent(id):'#');
}
function filter(wanted,save=true){
  const kind=$('kind').value,state=$('state').value;
  const group=rows.filter(r=>!kind||kind===r.kind);
  const gains=subset(group,r=>delta(r)==='gain'),losses=subset(group,r=>delta(r)==='loss');
  $('changes').textContent=(labels[kind]||'Все типы')+' · улучшений '+gains+' / ухудшений '+losses;
  active=group.filter(r=>{
    if(state==='unsafe')return r.arms.combined.unsafe;
    if(state==='miss')return r.answer!=null&&r.arms.combined.abstain;
    return !state||state===delta(r);
  });
  $('case').replaceChildren(...active.map(r=>new Option(r.id,r.id)));
  choose(active.some(r=>r.id===wanted)?wanted:active[0]?.id,save);
}
function start(){
  $('kind').value=$('state').value='';
  const target=new URLSearchParams(location.hash.slice(1)).get('case');
  filter(target,false);
  if(target&&target===$('case').value)$('explore').scrollIntoView();
}
for(const el of ['kind','state'])$(el).onchange=()=>filter($('case').value);
$('case').onchange=()=>choose($('case').value);
$('prev').onclick=()=>choose(active[$('case').selectedIndex-1].id);
$('next').onclick=()=>choose(active[$('case').selectedIndex+1].id);
$('reset').onclick=()=>{
  $('kind').value=$('state').value='';
  filter(rows[0].id);
};
addEventListener('hashchange',start);
overview();
start();
</script>
</body>
</html>
"""
