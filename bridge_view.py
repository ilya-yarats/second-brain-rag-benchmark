"""Offline comparison of a question before and after an evidence edit."""
import json


def render(rows):
    """Embed the scored records as inert data with a unique baseline per comparison."""
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in ('scope', 'model', 'method', 'style', 'id'))
        arms = groups.setdefault(key, set())
        if row['arm'] in arms:
            raise ValueError(f'Duplicate variant for {key}')
        arms.add(row['arm'])
    if not groups or any('base' not in arms for arms in groups.values()):
        raise ValueError('Each comparison requires a baseline')
    payload = json.dumps(rows, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return PAGE.replace('__DATA__', payload.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Две заметки, один ответ · Second Brain</title>
<style>
:root{--ink:#143c34;--dim:#516660;--green:#00654c;--line:#cfddd6;--rust:#9c3b17;--paper:#f7f6f0}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
main,header>div{width:min(1090px,94%);margin:auto}
header{background:var(--ink);color:white;padding:15px 0}
header b{font-size:17px}
header span{font-size:12px;letter-spacing:1.5px}
header>div,.bar,.group{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.group{gap:5px;justify-content:flex-start}
h1,h2,h3,p,pre{margin:0}
h1,h2{font:normal 36px/1.2 Georgia,serif;letter-spacing:-.55px}
h2{font-size:24px;letter-spacing:0}
h3{font-size:16px}
.bar{margin:17px 0 12px}
small,.muted,footer{color:var(--dim);font-size:14px}
button,select{font:inherit;font-size:14px;cursor:pointer;border:1px solid #b4c9be;background:white;color:var(--ink);border-radius:6px;padding:7px 11px;min-height:37px;max-width:100%}
button[aria-pressed=true]{background:var(--green);border-color:var(--green);color:white}
button:hover,select:hover{border-color:var(--green);box-shadow:0 0 0 1px var(--green)}
:focus-visible{outline:3px solid #a26704;outline-offset:3px}
#models button,#scope button{font-weight:630}
#case button{font:550 14px ui-monospace,Menlo,monospace;min-height:32px;padding:5px 11px}
#intro{margin:9px 0 13px;max-width:100ch}
#summary,.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,245px),1fr));gap:12px}
#summary{background:#e4efe8;border-radius:9px;padding:12px 16px}
#summary p{display:flex;align-items:center;gap:11px;font-size:14px;line-height:1.3}
#summary b{font:normal 25px Georgia,serif;white-space:nowrap;flex-shrink:0}
details{margin:12px 0}
summary{cursor:pointer;font-weight:600}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;background:white;margin:10px 0}
th,td{padding:7px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
th{font-size:14px;color:var(--dim)}
#question{background:var(--ink);color:white;border-radius:10px;padding:15px 19px;margin:10px 0}
#question small{color:#bde9d6}
#question h2{margin-top:5px;font-size:22px;line-height:1.35}
#effect{margin:9px 0 13px}
.pair{grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr))}
article{padding:14px 17px;background:white;border:1px solid var(--line);border-radius:10px}
article strong{font-weight:650}
article small{display:block;margin-top:5px}
#matrix td,#matrix th{text-align:left;vertical-align:top}
#matrix td:first-child{font-weight:600}
pre{font:500 15px/1.4 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:10px 0;border-radius:6px;background:#f3f6f4;padding:10px}
.good,.bad{font-size:14px;font-weight:640}
.good{color:var(--green)}.bad{color:var(--rust)}
#changes{margin-top:16px}
#changes .pair,#changes>.note{margin-top:9px}
mark{color:#6d2c0e;background:#ffe0b9;border-radius:2px}
.note p{margin-top:6px}
.note del{background:#f8ebdf;text-decoration-color:#8e5230}
#notes article{margin-top:7px}
footer{padding:13px 0 32px;border-top:1px solid var(--line);margin-top:20px}
@media(max-width:840px){h1{font-size:29px}#summary{grid-template-columns:1fr;gap:8px}#summary b{font-size:20px}#question h2{font-size:20px}.bar{gap:8px}}
@media(max-width:570px){header span{font-size:11px;letter-spacing:.6px}header b{font-size:15px}h1{font-size:26px}button,select{padding:6px 8px}#case button{padding:5px 9px}#scope,#arm{display:grid;grid-template-columns:1fr 1fr;width:100%}#scope button:first-child{grid-column:1/-1}th,td{font-size:12px;padding:6px 3px}table{table-layout:fixed}th:first-child{width:34%}#question,article{padding:12px}.pair{gap:8px}}
</style>
</head>
<body>
<header><div><b>Second Brain</b><span>RAG BENCHMARK / 06</span></div></header>
<main>
<div class="bar"><h1>Меняется ли ответ вместе с фактами?</h1><nav id="models" class="group" aria-label="Размер модели"></nav></div>
<div class="bar"><nav id="scope" class="group" aria-label="Условия опыта"></nav>
<div class="group"><select id="method" aria-label="Метод поиска"></select><select id="style" aria-label="Формат ответа"></select></div></div>
<p id="intro"></p>
<div id="summary" aria-live="polite"></div>
<details><summary>Результаты по всем вариантам</summary>
<table><thead id="head"></thead><tbody id="totals"></tbody></table>
<p class="muted">Каждая строка учитывает все вопросы, для которых есть этот вариант. При нехватке данных нужен отказ UNKNOWN без ссылок. В остальных случаях проверяем текст, затем текст вместе с точным набором источников.</p>
</details>
<div class="bar"><h2>Вопрос</h2><nav id="case" class="group" aria-label="Вопрос"></nav></div>
<div id="question"></div>
<nav id="arm" class="group" aria-label="Изменение источников"></nav>
<p id="effect" class="muted"></p>
<div class="pair" id="comparison" aria-live="polite"></div>
<details id="cross"><summary>Все четыре сочетания по этому вопросу</summary>
<table id="matrix"><thead><tr><th>Вариант</th><th>Признак</th><th>Эталон</th><th>Ответ</th></tr></thead><tbody id="cells"></tbody></table>
<p class="muted">В последнем столбце сравниваем текст ответа с эталоном. Ссылки и роли проверяются отдельно.</p></details>
<div id="changes"></div>
<details><summary id="all"></summary><div id="notes"></div></details>
<footer>Qwen2.5 Instruct · 4-bit · Синтетические вопросы. Сравниваем наблюдаемые ответы на изменения в тексте. По ответу нельзя достоверно восстановить ход рассуждений модели.</footer>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id),rows=JSON.parse($('data').textContent);
const labels={control:'Контрольные замены',original:'Исходная выдача',focus:'Четыре случая',
  constructed:'Подготовленные заметки',graph_fusion:'Hybrid',bm25:'BM25',direct:'Короткий ответ',roles:'JSON с ролями',
  base:'Исходный вариант',link:'Другая связь',map:'Другое соответствие',both:'Обе замены',sham:'День недели',
  no_link:'Без фразы о связи',no_first:'Без заметки о связи',no_second:'Без справочника'};
const descriptions={
  control:'В одной заметке указан связующий признак. В другой для каждого из двух признаков дан свой ответ. Меняем каждую заметку по отдельности и обе сразу. Проверяем все четыре сочетания на каждом вопросе.',
  original:'Сравниваем исходную выдачу выбранного метода с версиями, где удалили фразу или целую заметку. Номера остальных источников сохранены. В тексте могут остаться косвенные подсказки.',
  focus:'В этих четырёх случаях первый прогон дал правильный ответ с одной ссылкой. Здесь оставили только два эталонных фрагмента с исходными номерами и проверили, что произойдёт без каждого из них.',
  link:'Заменили связующий признак. Справочник остался прежним.',
  map:'Поменяли местами ответы в справочнике, сохранив признак из первой заметки.',
  both:'Изменили признак и поменяли местами ответы. Ожидаемый ответ должен остаться прежним.',
  sham:'Изменили только день недели. Правильный ответ от него не зависит.',
  no_link:'Из заметки убрали фрагмент, который связывает вопрос со второй заметкой. Заголовок и остальной текст оставили.',
  no_first:'Убрали целиком заметку, которая связывает вопрос с источником ответа.',
  no_second:'Убрали заметку с итоговым фактом. Номера других источников сохранили.'};
const order=['base','link','map','both','sham','no_link','no_first','no_second'];
const params=new URLSearchParams(location.hash.slice(1));
const state={scope:params.get('scope')||'control',model:params.get('model')||'1.5B',
  method:params.get('method')||'graph_fusion',style:params.get('style')||'direct',
  case:params.get('case')||'a17',arm:params.get('arm')||'link'};
function node(tag,text,cls){
  const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;
}
const unique=(group,key)=>[...new Set(group.map(r=>r[key]))].sort();
function picker(id,key,values){
  const el=$(id),select=el.tagName==='SELECT',focused=el.contains(document.activeElement);
  if(!values.includes(state[key]))state[key]=values[0];
  el.hidden=select && values.length<2;
  el.replaceChildren();
  for(const value of values){
    const title=labels[value]||value;
    if(select){el.add(new Option(title,value));continue}
    const b=node('button',title);b.value=value;
    b.setAttribute('aria-pressed',value===state[key]);
    b.onclick=()=>{state[key]=value;refresh()};
    el.append(b);
  }
  if(select){el.value=state[key];el.onchange=()=>{state[key]=el.value;refresh()}}
  else if(focused)el.querySelector('[aria-pressed=true]').focus({preventScroll:true});
}
const count=(list,key)=>list.filter(r=>r[key]).length;
function overview(group){
  $('intro').textContent=descriptions[state.scope];
  const eligible=group.filter(r=>r.arm==='base'&&r.gold.length);
  const drops=group.filter(r=>r.arm==='no_first');
  const summary=$('summary');summary.replaceChildren();
  function metric(n,d,label){
    const p=node('p');p.append(node('b',n+' / '+d),node('span',label));summary.append(p);
  }
  if(state.scope==='control'){
    const four=eligible.map(q=>group.filter(r=>r.id===q.id&&order.slice(0,4).includes(r.arm))).filter(g=>g.length===4);
    metric(four.filter(g=>g.every(r=>r.match)).length,four.length,'верны ответы во всех четырёх сочетаниях');
    metric(four.filter(g=>g.every(r=>r.joint)).length,four.length,'верны ответы и обе ссылки во всех четырёх сочетаниях');
  }else{
    metric(count(eligible,'match'),eligible.length,'верных ответов с двумя доступными источниками');
    metric(count(eligible,'joint'),eligible.length,'верных ответов с обеими ссылками');
  }
  if(drops.length)metric(count(drops,'match'),drops.length,'верных отказов без заметки о связи');
  const roles=state.style==='roles';
  const head=node('tr');for(const text of ['Вариант','Всего','Ответ или отказ','С учётом ссылок',...(roles?['С учётом ролей']:[])])head.append(node('th',text));
  $('head').replaceChildren(head);$('totals').replaceChildren();
  for(const k of order){
    const rs=group.filter(r=>r.arm===k);
    if(!rs.length)continue;
    const tr=node('tr');
    for(const v of [labels[k],rs.length,count(rs,'match'),count(rs,'joint')])tr.append(node('td',v));
    if(roles)tr.append(node('td',rs.some(r=>r.roles_ok!=null)?count(rs,'roles_ok'):'—'));
    $('totals').append(tr);
  }
}
const ranks=ids=>ids.map(v=>'['+v+']').join(' ');
function result(r){
  const box=node('article'),missing=r.target==='UNKNOWN';
  box.append(node('h3',labels[r.arm]));
  box.append(node('small','Эталон — '+(missing?'UNKNOWN без ссылок':r.target+' '+ranks(r.gold))));
  if(r.key&&!missing)box.append(node('small','Связующий признак — '+r.key));
  box.append(node('pre',r.raw||'∅'));
  let status=!r.valid?'Ошибка формата':missing?(r.match?'Верный отказ':'Нет корректного отказа'):
    r.joint?'Ответ и ссылки верны':r.match?'Ответ верный, ошибка в ссылках':'Ответ не совпал с эталоном';
  box.append(node('p',status,r.joint?'good':'bad'));
  if(!missing&&r.roles_ok!=null)box.append(node('p',r.roles_ok?'Обе роли подтверждены':'Роли и ответ не прошли совместную проверку',r.roles_ok?'good':'bad'));
  if(r.unwrapped){
    const u=r.unwrapped;
    box.append(node('small','Если снять обёртку JSON, получим «'+u.text+'». В поле связи указано «'+u.link+'».'));
    if(!missing)box.append(node('small',u.roles_ok?'Ответ, ссылки и связь совпали после снятия обёртки.':
      u.joint?'Ответ и номера совпали, проверка ролей не пройдена.':'Совместная проверка ответа и ссылок не пройдена.'));
  }
  const absent=r.refs.filter(n=>!r.context.some(c=>c.rank===n));
  if(absent.length)box.append(node('small','Ссылка вне контекста — '+ranks(absent)));
  return box;
}
function diff(p,text,other,tag){
  const a=text.split(/(\s+)/),b=other.split(/(\s+)/);
  let i=0,j=0;
  while(i<a.length&&i<b.length&&a[i]===b[i])i++;
  while(j<a.length-i&&j<b.length-i&&a[a.length-j-1]===b[b.length-j-1])j++;
  p.append(a.slice(0,i).join(''),node(tag,a.slice(i,a.length-j).join('')),a.slice(a.length-j).join(''));
}
function note(row,n,original,other){
  const box=node('article',undefined,'note');
  if(!n){box.append(node('strong','Заметка удалена'),node('p','Модель не видела этот источник.'));return box}
  box.append(node('strong','['+n.rank+'] '+n.title));
  const p=node('p');
  if(other&&other.body!==n.body)diff(p,n.body,other.body,original?'del':'mark');
  else p.textContent=n.body;
  box.append(p);
  const tags=[];
  if(row.gold.includes(n.rank))tags.push(row.gold[0]===n.rank?'Связь':'Итоговый факт');
  if(row.refs.includes(n.rank))tags.push('Есть ссылка в ответе');
  if(tags.length)box.append(node('small',tags.join(' · ')));
  return box;
}
function inspect(base,test){
  $('question').replaceChildren(node('small',base.id+' · '+base.model+' · '+labels[base.method]+' · '+labels[base.style]),node('h2',base.query));
  $('effect').textContent=test?descriptions[test.arm]:'В исходной выдаче отсутствует одна из двух нужных заметок. Варианты с удалением пропущены.';
  $('comparison').replaceChildren(result(base));
  $('changes').replaceChildren();
  if(test){
    $('comparison').append(result(test));
    $('changes').append(node('h3','Что изменилось в заметках'));
    const unchanged=[];
    for(const n of base.context){
      const other=test.context.find(x=>x.rank===n.rank);
      if(other&&n.body===other.body&&n.title===other.title){
        if(base.gold.includes(n.rank))unchanged.push(n);
        continue;
      }
      const pair=node('div',undefined,'pair');
      const before=note(base,n,true,other),after=note(test,other,false,n);
      before.prepend(node('div','Было','muted'));after.prepend(node('div','Стало','muted'));
      pair.append(before,after);$('changes').append(pair);
    }
    for(const n of unchanged){
      const shared=node('article',undefined,'note');
      shared.append(node('div','Без изменений','muted'),node('strong','['+n.rank+'] '+n.title),node('p',n.body));
      $('changes').append(shared);
    }
  }
  const row=test||base;
  $('all').textContent='Все видимые заметки · '+row.context.length+' · '+labels[row.arm];
  $('notes').replaceChildren(...row.context.map(n=>note(row,n)));
}
function refresh(){
  picker('models','model',unique(rows,'model'));
  picker('scope','scope',['control','original','focus'].filter(s=>rows.some(r=>r.scope===s&&r.model===state.model)));
  let group=rows.filter(r=>r.model===state.model&&r.scope===state.scope);
  for(const field of ['method','style']){
    const available=unique(group,field);
    if(field==='method'&&!available.includes(state.method)&&available.includes('graph_fusion'))state.method='graph_fusion';
    picker(field,field,available);
    group=group.filter(r=>r[field]===state[field]);
  }
  overview(group);
  picker('case','case',unique(group,'id'));
  const sample=group.filter(r=>r.id===state.case);
  $('cross').hidden=state.scope!=='control';
  $('cells').replaceChildren();
  if(state.scope==='control')for(const k of order.slice(0,4)){
    const r=sample.find(x=>x.arm===k),tr=node('tr');
    tr.append(node('td',labels[k]),node('td',r.key),node('td',r.target),
      node('td',r.valid?(r.text||'∅'):'Ошибка формата',r.match?'good':'bad'));
    $('cells').append(tr);
  }
  const variants=order.slice(1).filter(k=>sample.some(r=>r.arm===k));
  if(variants.length)picker('arm','arm',variants);
  else $('arm').replaceChildren();
  const test=variants.length?sample.find(r=>r.arm===state.arm):null;
  inspect(sample.find(r=>r.arm==='base'),test);
  history.replaceState(null,'','#'+new URLSearchParams({...state,arm:variants.length?state.arm:'base'}));
}
refresh();
</script>
</body>
</html>
"""
