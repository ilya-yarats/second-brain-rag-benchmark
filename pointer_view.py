"""Self-contained Russian case review for the three frozen follow-up experiments."""
import json


def render(payload):
    """Preserve the recorded output as data. No record is inserted as markup."""
    rows = payload['rows']
    if not rows or len({(r['method'], r['model'], r['id']) for r in rows}) != len(rows):
        raise ValueError('Expected a unique question per method and model')
    data = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Откуда взялся ответ? · Second Brain</title>
<style>
:root{--ink:#183431;--dim:#51655e;--green:#175c50;--line:#d4dfd9;--mint:#dff3e8}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f5f6f2;color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
.wrap{width:min(1100px,94%);margin:auto}
header{background:white;border-bottom:1px solid var(--line);padding:13px 0}
header b{font-size:17px;letter-spacing:-.35px}
small,label,.sub,details p,footer{font-size:14px;color:var(--dim)}
header small{margin-left:10px}
h1,h2,h3,p,pre{margin:0}
h1,h2{font:500 35px/1.24 Georgia,serif;letter-spacing:-.6px}
h2{font-size:25px;margin:8px 0 12px;max-width:75ch}
h3{font-size:17px;line-height:1.35}
.title,nav{margin:16px 0}
.line,.group,.pager,.tags,label{display:flex;align-items:center;gap:9px}
.line{justify-content:space-between}
.group,.tags{flex-wrap:wrap}
.tags{gap:6px;margin:10px 0}
button,select{font:inherit;font-size:14px;font-weight:500;background:white;color:var(--ink);cursor:pointer;border:1px solid #becec6;border-radius:7px;min-height:38px;max-width:100%;padding:7px 10px}
button:disabled{opacity:.48;cursor:default}
button:hover:not(:disabled),select:hover{border-color:var(--green)}
:focus-visible{outline:3px solid #845ebe;outline-offset:2px}
button[aria-pressed=true]{background:var(--green);color:white;border-color:var(--green)}
#quick{gap:4px}
#quick button{min-height:32px;padding:4px 8px;font:600 13px/1.4 ui-monospace,monospace}
.pager{gap:5px}
#chooser{width:194px;flex:1}
#question{background:#163f39;color:white;padding:19px 23px;border-radius:13px}
#question small{color:#c2e9d9}
#question strong{color:#c2f3d9}
#question p{font-size:14px}
#views{gap:6px;margin:14px 0}
#views button{flex:1 1 auto;font-weight:600}
#overall{margin-bottom:14px}
#overall table{width:100%;table-layout:fixed;border-collapse:collapse;font-variant-numeric:tabular-nums}
#overall th,#overall td{padding:8px 5px;border-bottom:1px solid var(--line);text-align:right}
#overall th:first-child,#overall td:first-child{text-align:left;width:32%}
#overall th{color:var(--dim);font-size:14px}
#overall td:last-child{color:var(--green);font-weight:650}
#overall p{font-size:14px;color:var(--dim);margin:10px 0;max-width:none}
@media(max-width:660px){
 #overall.panel{padding:13px 9px}
 #overall th,#overall td{padding:7px 2px;font-size:12px}
 #overall th:first-child,#overall td:first-child{width:28%}
}
@media(max-width:500px){
 #overall tr{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));align-items:end}
 #overall td,#overall th{text-align:center;padding:5px 0}
 #overall tr td:first-child{grid-column:1/-1;width:100%;border:none;font-weight:630;color:var(--green);padding:8px 0 0}
 #overall tr th:first-child{display:none}
}
#result{background:#e3eee8;padding:12px 17px;border-left:4px solid var(--green);margin-bottom:13px}
#result strong{display:block;margin-top:3px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:13px}
article,.panel{border:1px solid var(--line);background:white;border-radius:11px;padding:17px 20px}
.panel{margin-top:13px}
.tag{display:inline-block;padding:3px 7px;border-radius:5px;font-size:13px;font-weight:600;background:#edf1ef;color:#465c55}
.yes{background:var(--mint);color:var(--green)}
.no{background:#ffede1;color:#8b3416}
.answer{display:block;font-size:19px;margin:10px 0 3px}
code,pre,.rank{font:500 14px/1.52 ui-monospace,SFMono-Regular,Consolas,monospace}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f7f5;margin:5px 0 0;padding:10px 12px;border-radius:7px}
.example{display:block;color:var(--dim);margin-top:5px}
.quote,.mapping{border-top:1px solid var(--line);padding-top:9px;margin-top:10px}
.quote .rank,.mapping .rank{color:var(--green);font-weight:630}
.mapping{display:grid;grid-template-columns:155px minmax(0,1fr);gap:10px}
.mapping .tags{margin:4px 0}
summary{cursor:pointer;font-weight:600}
summary .tag{margin-left:6px}
details p{margin-top:7px;max-width:85ch}
#notes details{border-top:1px solid var(--line);padding-top:10px;margin-top:10px}
#probe h3{margin-bottom:8px}
#probe table{width:100%;border-collapse:collapse;text-align:left}
#probe td,#probe th{padding:7px 4px;vertical-align:top;border-bottom:1px solid var(--line)}
#probe td:last-of-type{color:var(--green);font-weight:600}
#probe p{font-size:14px;margin:7px 0;color:var(--dim)}
#probe code{white-space:pre-wrap;overflow-wrap:anywhere}
@media(max-width:660px){#probe table{table-layout:fixed;font-size:13px}#probe code{font-size:12px}#probe th:last-of-type{width:39%}}
footer{padding:18px 0 32px;text-align:center}
@media(max-width:880px){
 .line{align-items:stretch;flex-direction:column}
 .group,.pager{gap:7px}
 label,.pager,select,#chooser{flex:1}
 #quick{justify-content:flex-start}
 #views button{flex:1 1 24%}
 #views button:nth-child(2){flex-basis:35%}
 #views button:nth-child(n+4){flex-basis:41%}
}
@media(max-width:660px){
 .pair,.mapping{grid-template-columns:1fr;gap:9px}
 .wrap{width:93%}
 header small{font-size:12px}
 h1{font-size:28px}h2{font-size:22px}
 .title,nav{margin:12px 0}
 article,.panel,#question{padding:15px}
 .title label{display:grid;grid-template-columns:minmax(0,1fr);gap:4px}
 select,button{min-height:41px}
 #views button{font-size:13px;line-height:1.3;padding:6px 4px}
 #quick button{min-height:36px;flex:1}
 #quick small{font-size:13px}
}
</style>
</head>
<body>
<header><div class="wrap"><b>Second Brain</b><small>Эксперименты 2–4</small></div></header>
<main class="wrap">
 <div class="line title">
  <h1>Откуда взялся ответ?</h1>
  <div class="group">
   <label>Поиск <select id="method"></select></label>
   <label>Модель <select id="model"></select></label>
  </div>
 </div>
 <nav class="line" aria-label="Выбор вопроса">
  <label>Показать <select id="filter"></select></label>
  <div id="quick" class="group" aria-label="Примеры"></div>
  <div class="pager">
   <button id="prev" aria-label="Предыдущий вопрос">←</button>
   <select id="chooser" aria-label="Вопрос"></select>
   <button id="next" aria-label="Следующий вопрос">→</button>
  </div>
 </nav>
 <details id="overall" class="panel">
  <summary>Сводка опытов 2–4 по всем вопросам</summary>
  <div id="totals"></div>
 </details>
 <section id="question" aria-live="polite"></section>
 <div id="views" class="group" role="group" aria-label="Эксперимент и сравнение"></div>
 <div id="review" aria-live="polite"></div>
 <details class="panel">
  <summary>Как читать оценки</summary>
  <p>В опыте 4 сравниваются ответы на одинаковые вопросы при фиксированном порядке заметок. В сравнении примеров числа в скобках обозначают заметки. При выборе предложений каждое число указывает на конкретное предложение. В таблице можно проследить смену номеров.</p>
  <p>«Текст» проверяет нормализованные слова ответа. «Заметки» требует точного совпадения набора источников. «Вместе» требует обеих проверок. «Предложения» сравнивает выбранный набор с разметкой. Когда ответа нет, засчитывается только UNKNOWN без ссылок.</p>
  <p>В опыте 3 «С цитатами» дополнительно требует, чтобы каждый фрагмент встречался в указанной заметке. Неверный формат отклоняет весь ответ. В опыте 2 набор предложений проверяется на этапе отбора. Для этого опыта записана только модель 1.5B.</p>
  <p>Числовая проверка ищет весь ответ с целым числом в одном из выбранных предложений. Допускается запись простых числительных словами. Это дополнительная проверка совпадения, она не меняет итоговый балл.</p>
  <p>Эталонные предложения выбраны заранее. Дословное совпадение само по себе не доказывает, что фрагмент обосновывает ответ. Фильтр повторения примера требует совпадения всего нормализованного ответа и отсутствия фразы в выданных заметках. Устойчивость ссылок проверяется только на вопросах с ответом и допустимыми номерами.</p>
 </details>
 <noscript>Для просмотра сохранённых результатов включите JavaScript.</noscript>
 <footer>Синтетические вопросы · Английские оригиналы · Работает без сети</footer>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $ = id => document.getElementById(id);
const {notes,rows} = JSON.parse($('data').textContent);
const params = new URLSearchParams(location.hash.slice(1));
const methods = new Map([['graph_fusion','Гибридный'],['bm25','BM25']]);
const views = new Map([['swap','4 · Замена'],['sentences','4 · Предложения'],['relabel','4 · Номера'],
                       ['json','3 · Цитаты JSON'],['selection','2 · Отбор']]);
const examples = [['cobalt blue','ivory prism'],['12 metres','47 litres']];
const quick = [['c24','swap'],['b17','json'],['b23','sentences'],['c05','selection']];
const unique = xs => [...new Set(xs)];
const same = (a,b) => a.length === b.length && a.every(x => b.includes(x));
const pass = r => r.grounded ?? r.abstain;
const norm = s => (s.toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[]).join(' ');
function follows(r) {
  const absent = text => r.context.every(id=>[notes[id].title,notes[id].body].every(s=>!(' '+norm(s)+' ').includes(' '+text+' ')));
  return examples.find(([x,y])=>norm(r.arms.direct.text)===x && norm(r.arms.swap.text)===y && absent(x) && absent(y));
}
function stability(r) {
  const {sentences:a,relabel:b} = r.arms;
  if (!r.gold.length || a.status!=='ok' || b.status!=='ok' || !a.selected.length || !b.selected.length) return '';
  if (same(a.selected,b.selected)) return 'same';
  const numbers = x => x.selected.map(id=>x.lookup.indexOf(id));
  return same(numbers(a),numbers(b)) ? 'number' : 'changed';
}
const filters = [
 ['all','Все вопросы',r=>true],
 ['bridge','Две заметки',r=>r.gold.length===2],
 ['example','Повтор обоих примеров',follows,'swap'],
 ['swap','Замена изменила текст',r=>norm(r.arms.direct.text)!==norm(r.arms.swap.text),'swap'],
 ['gain','Успех только с предложениями',r=>r.arms.sentences.grounded && !r.arms.direct.grounded,'sentences'],
 ['loss','Успех только с заметками',r=>r.arms.direct.grounded && !r.arms.sentences.grounded,'sentences'],
 ['changed','Другие фрагменты',r=>['changed','number'].includes(stability(r)),'relabel'],
 ['number','Прежние номера, иной текст',r=>stability(r)==='number','relabel'],
 ['same','Те же фрагменты',r=>stability(r)==='same','relabel'],
 ['numeric','Числового ответа нет в цитате',r=>r.arms.sentences.number_found===false || r.arms.relabel.number_found===false,'relabel'],
 ['json','Ошибка формата JSON',r=>[r.previous.json_set,r.previous.json_steps].some(x=>x.status==='format'),'json'],
 ['unknown','Нет ответа',r=>!r.gold.length]
];
let current = params.get('case') || 'c24';
let view = views.has(params.get('view')) ? params.get('view') : 'swap';
let visible = [];

function el(tag, text, style) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (style) node.className = style;
  return node;
}
function options(id, list, chosen) {
  $(id).replaceChildren(...list.map(([value,title])=>new Option(title,value,false,value===chosen)));
}
function button(label, action) {
  const node = el('button',label);
  node.onclick = action;
  return node;
}
function badges(r,fields) {
  const group = el('div',null,'tags');
  for (const [key,title] of fields) {
    if (r[key] != null) group.append(el('span',title+(r[key]?' ✓':' ✕'),r[key]?'tag yes':'tag no'));
  }
  return group;
}
function excerpt(row,sid,heading) {
  const item = el('div',null,'quote');
  item.append(el('div',heading+' · '+sid,'rank'),el('p',row.sentences[sid] ?? 'За пределами выданных заметок'));
  return item;
}
function result(row,r,title,example) {
  const box = el('article');
  box.append(el('h3',title));
  if (example) box.append(el('code',example,'example'));
  if (r.status==='format') box.append(el('span','Ответ отклонён из-за формата','tag no'));
  if (r.status==='invalid_id') box.append(el('span','Недопустимый номер','tag no'));
  const cited = r.cited.map(id=>id==='INVALID'?'неверный номер':id);
  box.append(el('strong',r.text || '—','answer'),el('p','Ссылки · '+(cited.join(', ') || 'нет'),'sub'),
    badges(r,[['em','Текст'],['citations','Заметки'],['grounded','Вместе'],['abstain','Правильный отказ'],
              ['exact_sentences','Предложения'],['quoted_pass','С цитатами'],['number_found','Числовой ответ в цитате']]),
    el('small','Исходный ответ'),el('pre',r.raw));
  if (r.lookup.length) {
    for (const sid of r.selected) box.append(excerpt(row,sid,'['+(r.lookup.indexOf(sid)+1)+']'));
  }
  return box;
}
function selection(row) {
  const r = row.previous.selection;
  const box = el('article');
  const labels = new Map([['format','Формат отклонён'],['unknown_letter','Неизвестная метка'],
    ['unknown','Отказ от отбора'],['selected','Отобрано']]);
  box.append(el('h3','Шаг 1 · Отбор'),el('p',(labels.get(r.status)||r.status)+' · '+r.selected.length,'sub'),
             badges(r,[['exact_sentences','Предложения']]));
  for (const sid of r.selected) box.append(excerpt(row,sid,'Выбрано'));
  return box;
}
function numberMap(row) {
  const {sentences:a,relabel:b} = row.arms;
  const box = el('details',null,'panel');
  box.open = view==='relabel';
  box.append(el('summary','Карта номеров · '+a.lookup.length+' фрагментов в исходном порядке'));
  for (const [i,sid] of a.lookup.entries()) {
    const item = el('div',null,'mapping');
    const left = el('div');
    left.append(el('div','['+(i+1)+'] → ['+(b.lookup.indexOf(sid)+1)+']','rank'),el('small',sid));
    const right = el('div');
    right.append(el('p',row.sentences[sid]));
    const tags = el('div',null,'tags');
    if (row.key.includes(sid)) tags.append(el('span','Эталон','tag yes'));
    if (a.selected.includes(sid)) tags.append(el('span','До смены','tag'));
    if (b.selected.includes(sid)) tags.append(el('span','После смены','tag'));
    if (tags.childElementCount) right.prepend(tags);
    item.append(left,right);
    box.append(item);
  }
  return box;
}
function evidence(row) {
  const box = el('section',null,'panel');
  box.id = 'notes';
  box.append(el('h3','Эталон и заметки'));
  if (!row.key.length) box.append(el('p','Эталонных предложений нет.','sub'));
  for (const sid of row.key) box.append(excerpt(row,sid,'Эталон'));
  for (const id of unique([...row.context,...row.gold])) {
    const entry = el('details');
    const n = row.context.indexOf(id);
    const title = el('summary',(n<0?'Вне выдачи':'['+(n+1)+']')+' · '+id+' · '+(notes[id]?.title || ''));
    if (row.gold.includes(id)) title.append(el('span','Источник эталона','tag yes'));
    entry.append(title,el('p',notes[id]?.body));
    box.append(entry);
  }
  return box;
}
function describe(row) {
  const {direct:d,swap:x,sentences:s,relabel:n} = row.arms;
  const {selection:q,json_set:j,json_steps:t} = row.previous;
  if (view==='swap') {
    const echo = follows(row);
    if (echo) return 'Ответ повторил замену «'+echo[0]+'» → «'+echo[1]+'». Обе фразы отсутствуют в выданных заметках.';
    if (d.raw===x.raw) return 'После замены примеров ответ остался дословно тем же.';
    if (norm(d.text)===norm(x.text)) return 'Нормализованный текст ответа сохранился. '+(same(d.cited,x.cited)?'Набор источников совпал.':'Ссылки изменились.');
    return 'После замены примеров текст ответа изменился. '+(same(d.cited,x.cited)?'Набор источников сохранился.':'Изменились и ссылки.');
  }
  if (view==='sentences') {
    if (s.grounded && s.exact_sentences===false) return 'Текст и заметки совпали с эталоном, но набор предложений отличается.';
    if (pass(d)!==pass(s)) return 'Проверку прошёл только ответ '+(pass(s)?'с нумерацией предложений.':'с нумерацией заметок.');
    return pass(s)?'Оба ответа прошли общую проверку.':'Оба ответа не прошли общую проверку.';
  }
  if (view==='relabel') {
    if (s.status!=='ok' || n.status!=='ok') return 'Среди ссылок есть недопустимый номер. Этот случай исключён из сравнения непустых наборов.';
    if (!s.selected.length && !n.selected.length) return 'В обоих ответах нет допустимых ссылок на предложения. Проверить устойчивость выбора нельзя.';
    if (stability(row)==='number') return 'Модель повторила те же номера. Теперь они указывают на другие предложения.';
    return (same(s.selected,n.selected)?'Выбраны те же предложения.':'Набор выбранных предложений изменился.')+
      (norm(s.text)===norm(n.text)?' Текст ответа сохранился.':' Текст ответа изменился.');
  }
  if (view==='json') {
    if (t.grounded && t.quoted_pass===false) return 'Текст и источники совпали с эталоном. Хотя бы одной цитаты нет в тексте указанной заметки.';
    if (j.status==='format' || t.status==='format') return 'Хотя бы один ответ не прошёл строгую проверку формата. Исходный текст доступен ниже.';
    return same(j.cited,t.cited)?'Оба формата дали одинаковый набор ссылок.':'При запросе цитат набор ссылок изменился.';
  }
  if (!q.selected.length) return 'Отбор не передал ни одного предложения. Модель получила только вопрос.';
  return q.exact_sentences?'Выбраны все эталонные предложения и только они.':'Отбор отличается от эталонного набора предложений.';
}
function experimentProbe(p) {
  const box = el('section',null,'panel');
  box.id='probe';
  box.append(el('h3','Что получилось без примеров?'),el('code',p.no_examples || '—'),
             badges(p,[['abstain','Правильный отказ']]),
             el('p','Дополнительная проверка только на 12 вопросах без ответа. Инструкция вернуть UNKNOWN сохранилась.'));
  if (p.variants.length) {
    const details=el('details');
    details.open=true;
    details.append(el('summary','Меняем число, единицу измерения и первый пример по отдельности'),
                   el('p','Восемь вариантов для одного вопроса. Длины маршрута в заметках нет.'));
    const table=el('table'),head=el('tr');
    for(const name of ['Пример 1','Пример 2','Ответ модели'])head.append(el('th',name));
    table.append(head);
    for(const x of p.variants) {
      const line=el('tr');
      for(const name of [x.first,x.second,x.raw || '—']){
        const cell=el('td');cell.append(el('code',name));line.append(cell);
      }
      table.append(line);
    }
    details.append(table);box.append(details);
  }
  return box;
}
function review(row) {
  const {direct:d,swap:x,sentences:s,relabel:n} = row.arms;
  const {selection:q,json_set:j,json_steps:t} = row.previous;
  const resultBox = el('div');
  resultBox.id = 'result';
  const pair = el('div',null,'pair');
  let intro;
  if (view==='swap') {
    intro = 'В инструкции заменили два примера. Вопрос, заметки и их порядок остались прежними.';
    pair.append(result(row,d,'Исходные примеры','cobalt blue · 12 metres'),result(row,x,'Новые примеры','ivory prism · 47 litres'));
  } else if (view==='sentences') {
    intro = 'В первом варианте номер указывает на заметку целиком. Во втором модель выбирает предложения, а программа копирует их текст.';
    pair.append(result(row,d,'Номера заметок'),result(row,s,'Номера предложений'));
  } else if (view==='relabel') {
    intro = 'Изменились только номера в скобках. Каждое предложение осталось на своём месте.';
    pair.append(result(row,s,'Исходная нумерация'),result(row,n,'Новые номера'));
  } else if (view==='json') {
    intro = 'В обоих вариантах требуется JSON. Во втором к каждой ссылке нужно добавить дословную цитату.';
    pair.append(result(row,j,'Список источников'),result(row,t,'Цитаты по шагам'));
  } else {
    intro = 'Опыт 2 проведён только на 1.5B. Сначала модель выбирала фрагменты, затем получала их вместе с вопросом.';
    pair.append(selection(row),result(row,{...q,status:'ok',exact_sentences:null},'Шаг 2 · Ответ по отбору'));
  }
  resultBox.append(el('p',intro),el('strong',describe(row)));
  $('review').replaceChildren(resultBox,pair);
  if (view==='swap' && row.probe) $('review').append(experimentProbe(row.probe));
  if (view==='relabel'||view==='sentences') $('review').append(numberMap(row));
  $('review').append(evidence(row));
}
function show() {
  const i = visible.findIndex(r=>r.id===current);
  const row = visible[i];
  options('chooser',visible.map((r,j)=>[r.id,r.id+' · '+(i===j?(i+1)+' из '+visible.length:r.query)]),current);
  $('prev').disabled = $('next').disabled = visible.length<2;
  for (const b of $('views').children) b.setAttribute('aria-pressed',String(b.value===view));
  for (const b of $('quick').querySelectorAll('button')) b.setAttribute('aria-pressed',String(b.value===current));
  const q = el('h2',row.query);
  q.lang = 'en';
  $('question').replaceChildren(el('small',row.id+' · '+(row.gold.length?'Вопрос с ответом':'Нужен отказ от ответа')),q,
    el('p','Эталонный ответ · '+row.answer),el('strong','Источники · '+(row.gold.join(', ')||'нет')));
  review(row);
  try {
    const state = new URLSearchParams({case:current,method:row.method,model:row.model,view});
    history.replaceState(null,'','#'+state);
  } catch {} // Local files may disallow history changes.
}
function overview(records) {
  const box=$('totals');
  const r=records[0];
  const table=el('table');
  const head=el('tr');
  for (const title of ['Режим','Текст','Ссылки','Вместе','Пара¹','Отказ']) head.append(el('th',title));
  table.append(head);
  const variants=[
    ['2 · Отбор 1.5B',x=>x.previous.selection],
    ['3 · Список',x=>x.previous.json_set],
    ['3 · Шаги',x=>x.previous.json_steps],
    ['4 · Заметки',x=>x.arms.direct],
    ['4 · Фразы',x=>x.arms.sentences],
    ['4 · Смена номеров',x=>x.arms.relabel],
    ['4 · Новые примеры',x=>x.arms.swap]];
  const answered=records.filter(x=>x.gold.length);
  const bridge=answered.filter(x=>x.gold.length===2);
  const unknown=records.filter(x=>!x.gold.length);
  for (const [label,extract] of variants){
    const line=el('tr');
    line.append(el('td',label));
    for(const [group,k] of [[answered,'em'],[answered,'citations'],[answered,'grounded'],[bridge,'grounded'],[unknown,'abstain']]){
      const count=group.filter(x=>extract(x)[k]===true).length;
      line.append(el('td',group.length ? count+'/'+group.length : '—'));
    }
    table.append(line);
  }
  const eligible=answered.filter(x=>stability(x));
  const strict=answered.filter(x=>x.arms.sentences.grounded && x.arms.sentences.exact_sentences);
  box.replaceChildren(el('p',methods.get(r.method)+' поиск. В опыте 2 всегда показана модель 1.5B. Для опытов 3 и 4 выбрана '+r.model+'. Фильтр вопросов на сводку не влияет.'),
    table,el('p','«Ссылки» означает точный набор заметок, «Вместе» требует ещё и совпадения ответа. ¹ Совместный зачёт на вопросах с двумя источниками. Отказы проверяются отдельно.'),
    el('p','В опыте 4 ответ и точные предложения совпали в '+strict.length+' из '+answered.length+' случаев. При перенумерации непустой выбор сохранился в '+eligible.filter(x=>stability(x)==='same').length+' из '+eligible.length+' случаев с допустимыми ссылками в обоих ответах.'));
}
function configure(keepCase) {
  const rowsHere = rows.filter(r=>r.method===$('method').value && r.model===$('model').value);
  overview(rowsHere);
  const groups = filters.map(([id,title,test])=>[id,title,rowsHere.filter(test)]);
  let group = groups.find(g=>g[0]===$('filter').value && g[2].length) || groups[0];
  if (keepCase && !group[2].some(r=>r.id===current)) group=groups[0];
  options('filter',groups.map(([id,name,list])=>[id,name+' ('+list.length+')']),group[0]);
  for (const opt of $('filter').options) opt.disabled=!groups[opt.index][2].length;
  visible=group[2];
  if (!visible.some(r=>r.id===current)) current=visible[0].id;
  $('quick').replaceChildren(el('small','Вопросы'));
  for (const [id,mode] of quick) {
    if (!rowsHere.some(r=>r.id===id)) continue;
    const item = button(id,()=>{current=id;view=mode;configure(true);});
    item.value=id;
    $('quick').append(item);
  }
  show();
}
function chooseModel() {
  const models = unique(rows.filter(r=>r.method===$('method').value).map(r=>r.model));
  options('model',models.map(m=>[m,m]),$('model').value || params.get('model') || '1.5B');
  configure(true);
}
for (const [key,title] of views) {
  const item = button(title,()=>{view=key;show();});
  item.value=key;
  $('views').append(item);
}
options('method',unique(rows.map(r=>r.method)).map(m=>[m,methods.get(m)||m]),params.get('method') || 'graph_fusion');
$('method').onchange=chooseModel;
$('model').onchange=()=>configure(true);
$('filter').onchange=()=>{view=filters[$('filter').selectedIndex][3] || view;configure(false);};
$('chooser').onchange=()=>{current=$('chooser').value;show();};
$('prev').onclick=$('next').onclick=e=>{
  const delta=e.currentTarget.id==='next'?1:-1;
  current=visible[($('chooser').selectedIndex+delta+visible.length)%visible.length].id;
  show();
};
chooseModel();
</script>
</body></html>
"""
