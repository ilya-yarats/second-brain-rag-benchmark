"""Generate the portable, offline Russian review from the local logs."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

PAGE = r"""<!DOCTYPE html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Second Brain · Проверка источников</title>
<style>
:root{--bg:#f5f5f0;--ink:#163237;--sub:#53676b;--rule:#d6dfda;--teal:#006659;--mint:#e1f3e9;--red:#9c3427;--rose:#feebe4}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--bg);font:16px/1.47 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}
main{width:min(1120px,94%);margin:24px auto 48px}
h1,h2,h3,p{margin:0}header{background:#113639;color:#f8f8f1;padding:25px 30px 27px;border-radius:17px}
h1{font:normal clamp(30px,4vw,44px)/1.16 Georgia,serif;letter-spacing:-.7px;margin:17px 0 9px}
header p{color:#d8e7e3;max-width:75ch}h2{font-size:21px;line-height:1.35}h3{font-size:16px}
.line,.flow{display:flex;flex-wrap:wrap;gap:10px;align-items:center}.line{justify-content:space-between}
.kicker{font:600 12px/1.4 ui-monospace,monospace;letter-spacing:1.2px;color:#abdece;text-transform:uppercase}
button,select{font:inherit;font-size:14px;cursor:pointer;border-radius:9px;border:1px solid #c3d0cc;padding:9px 13px;color:var(--ink);background:white;min-height:40px}
button:hover:not([disabled]),select:hover{border-color:var(--teal);background:#eff8f3}
button[aria-pressed=true],button[aria-pressed=true]:hover{color:white;background:var(--teal);border-color:var(--teal)}
button:disabled{opacity:.5;cursor:default}
:focus-visible{outline:3px solid #d5891b;outline-offset:3px}
header .flow{border:1px solid #67958d;border-radius:11px;padding:3px;gap:3px}
header button{color:#dceae5;background:transparent;border-color:transparent;min-height:34px;padding:6px 12px}
header button[aria-pressed=true],header button[aria-pressed=true]:hover,header button:hover:not([disabled]){background:#c9efdf;color:#0a443a;border-color:transparent}
.grid,.twins{display:grid;gap:12px;grid-template-columns:repeat(5,minmax(0,1fr));margin:14px 0}
.twins{grid-template-columns:repeat(2,minmax(0,1fr))}
.card,article,details{background:white;border:1px solid var(--rule);border-radius:13px;padding:18px}
.card b{font-weight:600;font-size:15px}.score{font-size:29px;line-height:1.2;font-weight:650;letter-spacing:-.5px;margin:8px 0 12px;font-variant-numeric:tabular-nums}
.score span{font-size:21px;font-weight:400;color:var(--sub)}.score small{font-weight:400;font-size:17px}
.bar{height:5px;background:#eaf0ed;margin:4px 0;border-radius:8px;overflow:hidden}
.bar i{display:block;height:100%;background:#97a7a8;border-radius:8px}.bar.new i{background:var(--teal)}
.sub,small{font-size:14px;color:var(--sub)}.metricsNote{margin:0 2px 22px}
#summary{margin:8px 0}.nav{border-top:1px solid #cbd8d3;padding-top:19px}
#filters{gap:6px;margin:13px 0}#filters span{font-weight:650;margin-left:6px;font-variant-numeric:tabular-nums}
.pager{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:8px 0 12px}#chooser{flex:1;min-width:0;max-width:100%;text-overflow:ellipsis}
.pager button{font-size:19px;padding:5px 15px}article{padding:24px 27px}#question{font:normal clamp(23px,2.4vw,30px)/1.26 Georgia,serif;max-width:70ch;margin:13px 0}
code,.mono{font:500 14px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace;overflow-wrap:anywhere;white-space:pre-wrap}
.badge{display:inline-block;border-radius:6px;padding:3px 8px;font-size:13px;font-weight:600;line-height:1.5;background:#edf1f0;color:#47605d}
.ok{background:var(--mint);color:var(--teal)}.bad{background:var(--rose);color:var(--red)}
.reply{display:flex;flex-direction:column;gap:10px;background:#f7f9f7;min-width:0}.reply code{flex:1;font-size:16px}
.analysis{padding:15px 18px;background:#edf3f2;border-left:4px solid var(--teal);margin:14px 0}.analysis p{margin-top:5px}.analysis code{font-size:15px}
.ref{color:var(--sub);font-size:15px}.ref strong{color:var(--ink)}
.passage{padding:13px 0;border-top:1px solid var(--rule);display:grid;grid-template-columns:165px 1fr;gap:14px}
.passage strong{font-size:14px;font-weight:600}.quote{margin:3px 0 0;overflow-wrap:anywhere}.passage .mono{margin-bottom:5px}
#snippets{margin:12px 0 6px}.note{border-top:1px solid var(--rule);padding:12px 0}
details{margin-top:14px;padding:13px 18px}summary{cursor:pointer;font-size:15px;font-weight:600}
details[open] summary{margin-bottom:12px}.refcode{display:block;padding:10px 12px;background:#f5f6f1;border-radius:7px;margin:9px 0 0}
.empty{padding:20px}footer{padding:15px 2px}#filterInfo{margin:10px 0}
@media(max-width:1030px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.grid .card:last-child{grid-column:1/-1}.score{font-size:26px}}
@media(max-width:620px){main{margin-top:10px}.twins,.passage{grid-template-columns:minmax(0,1fr)}.passage{gap:6px}.passage .mono{display:inline;margin-right:12px}.card{padding:12px}.grid{gap:7px}.grid b{display:block;font-size:14px}.score{font-size:23px}.score small{font-size:15px}article,header{padding:17px}.pager span{display:none}.pager button{padding:4px 9px}#filters button{padding:7px 9px}.analysis{padding:12px}#chooser{font-size:16px}.flow{gap:5px}details{padding:12px}}
@media print{body{background:white}main{width:100%;margin:0}header{color:var(--ink);background:white;padding:0}header p,.kicker{color:var(--sub)}#filters,.pager,header .flow,footer,details:not([open]){display:none}article,.card{break-inside:auto}.twins,.passage{break-inside:avoid}.grid{grid-template-columns:repeat(4,1fr)}}
</style></head><body><main>
<header><div class="line"><span class="kicker">Second Brain &nbsp; / &nbsp; Эксперимент 02</span>
<div class="flow" role="group" aria-label="Вариант поиска"><button data-method="graph_fusion" aria-pressed="true">Гибридный поиск</button><button data-method="bm25" aria-pressed="false">BM25</button></div></div>
<h1>Что меняет отбор фрагментов?</h1>
<p>В обоих запусках порядок пяти найденных заметок одинаков. Сначала Qwen отвечала по полным заметкам. Во втором запуске она выбирала предложения и формировала ответ по выбранным фрагментам.</p></header>
<section aria-label="Итоги для выбранного метода"><div class="grid" id="scores"></div>
<div class="sub metricsNote"><p>Серые полосы показывают ответ по полным заметкам, зелёные — после строгого отбора. Ссылка засчитывается только на заметку, из которой читателю показали хотя бы одно предложение.</p><p id="summary"></p></div>
<details><summary>Как отбор и формат повлияли на результат</summary><div id="steps"></div></details></section>
<section class="nav" aria-label="Выбор вопроса"><div class="line"><h2>Разбор ответов</h2><small id="counts"></small></div>
<div class="flow" id="filters" role="group" aria-label="Группа вопросов"></div>
<p id="filterInfo" class="sub"></p>
<div class="pager"><button id="prev" aria-label="Предыдущий вопрос">←</button><select id="chooser" aria-label="Вопрос"></select><button id="next" aria-label="Следующий вопрос">→</button><span id="place" class="sub" role="status"></span></div></section>
<article id="focus"></article>
<details><summary>Как читать результаты</summary>
<p>Для 60 вопросов с ответом полнота ссылок означает, что читатель увидел и указал все нужные заметки. Точный набор исключает лишние и недопустимые ссылки. Совместный зачёт требует точного набора и совпадения текста после нормализации. На остальных 12 вопросах нужен ответ UNKNOWN без ссылки.</p>
<p style="margin-top:9px">Разметка задаёт конкретный набор необходимых предложений. Полный отбор допускает лишние предложения. Точный отбор требует совпадения всего набора. Совпадение с эталоном проверяется механически. Например, «18 metres» и «eighteen metres» дают разный результат.</p>
<p style="margin-top:9px">Буквы обозначают предложения в пяти исходных заметках. Цифры в квадратных скобках указывают на исходные позиции заметок. После отбора позиции и заголовки сохранялись. В отдельной диагностике модель видела эталонные предложения, если все нужные заметки попали в пятёрку. Эти ответы не входят в сводку.</p>
</details>
<footer class="sub">Qwen2.5 1.5B Instruct · 4 бита · 72 вопроса × 2 метода поиска · Локальный отчёт</footer>
<noscript>Для просмотра сохранённых результатов включите JavaScript.</noscript></main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $=id=>document.getElementById(id), rows=JSON.parse($('data').textContent);
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const kinds={direct:'Прямой вопрос',paraphrase:'Перефразировка',conflict:'Изменённое правило',bridge:'Две заметки',unanswerable:'Нет ответа'};
const hasGold=r=>r.gold.length>0;
const lost=r=>r.pass0&&!r.valid_pass1, gained=r=>!r.pass0&&r.valid_pass1;
const filters=[
['all','Все',r=>true,'Сравните ответы на один вопрос. При переключении метода сохраняется выбранный вопрос, если он попадает в фильтр.'],
['part','Одна из двух ссылок',r=>r.cohort==='partial','Раньше текст совпал, но модель сослалась только на одну из двух необходимых заметок.'],
['errors','Ошибки ссылок',r=>Boolean(r.cohort),'В первом запуске текст совпал с эталоном, но ссылки отсутствовали, были неполными или ошибочными.'],
['two','Две заметки',r=>r.kind==='bridge','Для обоснования ответа нужна цепочка из двух заметок.'],
['won','Исправлено',gained,'Второй ответ прошёл проверку, первый — нет. Включены проверки на отсутствие ответа.'],
['lost','Ухудшение',lost,'Первый ответ прошёл проверку, второй — нет. Включены проверки на отсутствие ответа.'],
['after','Ошибка после отбора',r=>hasGold(r)&&r.complete&&!r.valid_pass1,'Модель выбрала все обязательные предложения, но не прошла совместную проверку текста и ссылок.'],
['unseen','Скрытые источники',r=>r.unseen.length>0,'В ответе есть ссылка на недоступную заметку или неверную позицию. Даже случайное совпадение с номером эталонной заметки не засчитывается.'],
['format','Формат',r=>r.status==='format','Строгий разбор отклонил формат ответа. Можно посмотреть, как изменился ответ с более гибким разбором меток.'],
['unknown','Нет ответа',r=>!hasGold(r),'В заметках нет ответа. Ожидается UNKNOWN без ссылок.']
];
let method='graph_fusion', filter='all', current='b23', shown=[];
const sum=(rs,key)=>rs.filter(r=>r[key]).length;
const count=(rs,mode,key)=>rs.filter(r=>r.scores[mode][key]).length;
function precision(rs,mode){
 const hits=rs.reduce((n,r)=>n+r.scores[mode].hits,0);
 const cited=rs.reduce((n,r)=>n+r.scores[mode].cited.length,0);
 return cited?hits+' из '+cited:'нет ссылок';
}
const badge=(label,style='')=>'<span class="badge '+style+'">'+esc(label)+'</span>';
const check=(flag,label)=>badge(label+(flag?' ✓':' ×'),flag?'ok':'bad');
function scorecard(a,b,n,label){
 return '<div class="card"><b>'+label+'</b><div class="score">'+a+' <span>→</span> '+b+' <small>из '+n+'</small></div>'+
 [a,b].map((v,i)=>'<div class="bar '+(i?'new':'')+'"><i style="width:'+v/n*100+'%"></i></div>').join('')+'</div>';
}
function update(){
 const rs=rows.filter(r=>r.method===method).sort((a,b)=>a.id.localeCompare(b.id));
 const ans=rs.filter(hasGold), missing=rs.filter(r=>!hasGold(r));
 for(const b of document.querySelectorAll('[data-method]'))b.setAttribute('aria-pressed',String(b.dataset.method===method));
 $('scores').innerHTML=[['text','Текст ответа',ans],['complete','Полнота ссылок',ans],['exact','Точный набор',ans],['passed','Ответ и ссылки',ans],['passed','Верный отказ',missing]].map(([k,s,g])=>scorecard(count(g,'direct',k),count(g,'strict',k),g.length,s)).join('');
 const full=ans.filter(r=>r.complete), available=ans.filter(r=>r.available), four=ans.filter(r=>r.cohort==='partial');
 $('summary').innerHTML='Среди отдельных ссылок на 60 вопросах с ответом верны <b>'+precision(ans,'direct')+'</b> до отбора и <b>'+precision(ans,'strict')+'</b> после. По старой проверке номеров точный набор совпал в '+sum(ans,'cite1')+' из 60 случаев после отбора. С учётом видимости зачтено <b>'+sum(ans,'valid_cite1')+' из 60</b>.';
 $('steps').innerHTML=[
   'Все необходимые заметки были в выдаче для '+available.length+' из 60 вопросов. В '+(available.length-full.length)+' случаях после отбора не хватало хотя бы одного эталонного предложения.',
   'При повторе с полными заметками совпали '+rs.filter(r=>r.raw0===r.replay).length+' из 72 ответов. Полный отбор предложений и совместный зачёт получены в '+sum(full,'valid_pass1')+' из 60 случаев.',
   'Строгий разбор отклонил формат в '+rs.filter(r=>r.status==='format').length+' из 72 случаев. Отдельный разбор с допуском пояснений и одиночных букв дал '+count(ans,'relaxed','complete')+' полных наборов, '+count(ans,'relaxed','exact')+' точных и '+count(ans,'relaxed','passed')+' совместных зачётов из 60. Проверка учитывает видимость после повторного отбора.',
   'Если подставить эталонные фрагменты там, где все источники доступны, совпали текст и ссылки в '+sum(available,'passOracle')+' из '+available.length+' случаев. На тех же вопросах при полном контексте — '+sum(available,'pass0')+', после отбора — '+sum(available,'valid_pass1')+'.',
   'В группе «Одна из двух ссылок» при подстановке эталонных предложений совпали '+sum(four,'textOracle')+' из '+four.length+' текстов. Обе ссылки оказались верны в '+sum(four,'citeOracle')+' случаях.',
   'Точность отдельных ссылок — доля ссылок на показанные эталонные заметки среди всех указанных ссылок. Повторы одной ссылки в ответе считаются один раз.'
 ].map(x=>'<p style="margin:10px 0">'+esc(x)+'</p>').join('');
 const active=filters.find(f=>f[0]===filter);
 shown=rs.filter(active[2]);
 $('filters').innerHTML=filters.map(([key,name,fn])=>{
 const n=rs.filter(fn).length;
 return '<button data-key="'+key+'" aria-pressed="'+(filter===key)+'" '+(!n?'disabled':'')+'>'+name+'<span>'+n+'</span></button>'}).join('');
 if(!shown.length){filter='all';return update()}
 if(!shown.some(r=>r.id===current))current=shown[0].id;
 const focusable=shown.filter(hasGold);
 const subgroup=focusable.length===shown.length;
 $('counts').textContent=shown.length+' из '+rs.length;
 $('filterInfo').innerHTML=active[3]+(subgroup?' <strong>Ответ и ссылки совпали в '+sum(shown,'pass0')+' → '+sum(shown,'valid_pass1')+' из '+shown.length+' случаев. Полный отбор — '+sum(shown,'complete')+' из '+shown.length+'.</strong>':'');
 $('chooser').innerHTML=shown.map(r=>'<option value="'+esc(r.id)+'">'+esc(r.id+' · '+r.query)+'</option>').join('');
 display();
}
function reply(r,mode,label,output){
 const s=r.scores[mode];
 return '<section class="card reply"><div class="line"><h3>'+label+'</h3>'+badge(s.passed?'Зачёт':'Не зачтено',s.passed?'ok':'bad')+'</div><code lang="en">'+esc(output||'∅')+'</code><div class="flow">'+
 (hasGold(r)?check(s.text,'Текст')+check(s.complete,'Полнота ссылок')+check(s.exact,'Точный набор'):check(s.passed,'Отказ без ссылок'))+'</div>'+
 (s.unseen.length?'<p style="color:#8d3128">Недоступные источники — '+esc(s.unseen.join(', '))+'.</p>':'')+'</section>';
}
function diagnosis(r){
 const missing=r.gold.filter(id=>!r.context.includes(id));
 let head=!hasGold(r)?'Проверка отказа':missing.length?'В выдаче нет '+missing.join(', '):r.exact?'Выбран точный набор предложений':r.complete?'Выбраны все нужные предложения и лишние фрагменты':'Отбор пропустил часть доказательств';
 if(['unknown_letter','format'].includes(r.status))head='Некорректный формат или код предложения';
 else if(r.status==='unknown'&&!missing.length)head='Модель не выбрала предложений';
 const outcome=!hasGold(r)?(r.valid_pass1?'Второй ответ корректно отмечает отсутствие сведений.':'Второй ответ не прошёл проверку на отказ.'):
 r.cite1&&!r.valid_cite1?'Номера совпали с эталоном, но читатель не видел всех нужных заметок. Набор ссылок не засчитан.':
 r.valid_pass1?(r.complete?'Совпали и текст, и набор ссылок.':'Текст и ссылки совпали даже при неполном наборе предложений.'):
 r.text1?'Текст совпал, набор ссылок отличается.':r.valid_cite1?'Заметки указаны верно, текст не совпал с эталоном.':'Текст и набор ссылок отличаются от эталона.';
 return '<div class="analysis"><h3>'+esc(head)+'</h3><p>'+outcome+'</p><p class="sub">Вывод на этапе отбора &nbsp; <code>'+esc(r.extract||'∅')+'</code></p></div>';
}
function snippets(r){
 const rows=r.candidates.map(c=>{
  const need=r.expected.includes(c.id), selected=r.selected.includes(c.id);
  const mark=need?(selected?badge('Выбрано','ok'):badge('Пропущено','bad')):selected?badge('Лишнее','bad'):badge('Вне отбора');
  const html='<div class="passage"><div><div class="mono">['+esc(c.letter)+'] '+esc(c.id)+'</div>'+mark+'</div><div><strong>['+esc(c.rank)+'] '+esc(c.title)+'</strong><p lang="en" class="quote">'+esc(c.text)+'</p></div></div>';
  return {include:need||selected,html};
 });
 const unavail=r.expected.filter(key=>!r.candidates.some(c=>c.id===key));
 const active=rows.filter(x=>x.include).map(x=>x.html).join('');
 return '<section id="snippets"><h3>Предложения из заметок</h3><p class="sub" style="margin:4px 0 10px">В эталоне — '+esc(r.expected.join(', ')||'нет')+'. В отборе — '+esc(r.selected.join(', ')||'нет')+'.</p>'+
 (unavail.length?'<p style="color:var(--red);margin-bottom:10px">В пятёрке отсутствуют '+esc(unavail.join(', '))+'.</p>':'')+
 (active||'<p class="sub">В выдаче нет выделенных предложений.</p>')+
 '<details><summary>Все предложения в исходном порядке · '+rows.length+'</summary>'+rows.map(x=>x.html).join('')+'</details></section>';
}
function display(){
 const i=shown.findIndex(r=>r.id===current), r=shown[i];
 $('prev').disabled=i===0;$('next').disabled=i===shown.length-1;
 $('chooser').value=current;$('place').textContent=(i+1)+' / '+shown.length;
 const change=gained(r)?badge('Исправлено','ok'):lost(r)?badge('Ухудшение','bad'):badge('Итог проверки прежний');
 $('focus').innerHTML='<div class="line"><div class="flow"><strong class="mono">'+esc(r.id)+'</strong>'+badge(kinds[r.kind]||r.kind)+'</div>'+change+'</div>'+
 '<h2 lang="en" id="question">'+esc(r.query)+'</h2><p class="ref">Эталонный ответ &nbsp;<strong lang="en">'+esc(r.answer)+'</strong> &nbsp; · &nbsp; Источники &nbsp;<strong>'+esc(r.gold.join(', ')||'нет')+'</strong></p>'+
 '<div class="twins">'+reply(r,'direct','Полные заметки',r.raw0)+reply(r,'strict','После отбора',r.raw1)+'</div><p class="sub">Порядок заметок &nbsp; '+r.context.map((id,j)=>'['+(j+1)+'] '+esc(id)).join(' &nbsp; · &nbsp; ')+'</p>'+
 diagnosis(r)+(r.status==='format'?'<details><summary>Что даёт более гибкий разбор меток</summary><p>Выбраны '+esc(r.relaxed_ids.join(', ')||'—')+'.</p>'+reply(r,'relaxed','После повторного разбора',r.relaxed)+'</details>':'')+snippets(r)+(r.oracle!=null?'<details><summary>Ответ по эталонным предложениям</summary><p class="sub">Отдельная проверка с подсказкой. В сводку не входит.</p><code lang="en" class="refcode">'+esc(r.oracle||'∅')+'</code></details>':'');
}
for(const b of document.querySelectorAll('[data-method]'))b.onclick=()=>{method=b.dataset.method;update()};
$('filters').onclick=e=>{const b=e.target.closest('button');if(!b)return;filter=b.dataset.key;update();$('filters').querySelector('[aria-pressed=true]').focus({preventScroll:true})};
$('chooser').onchange=e=>{current=e.target.value;display()};
for(const [name,step] of [['prev',-1],['next',1]])$(name).onclick=()=>{current=shown[shown.findIndex(r=>r.id===current)+step].id;display()};
update();
</script></body></html>"""


def render(rows):
    if len(rows) != 144 or len({(r["id"], r["method"]) for r in rows}) != 144:
        raise ValueError("Expected exactly 144 unique question and method pairs")
    for method in ("bm25", "graph_fusion"):
        subset = [r for r in rows if r["method"] == method]
        if len(subset) != 72 or sum(bool(r["gold"]) for r in subset) != 60:
            raise ValueError("Expected 60 answerable questions per method plus 12 abstentions")
    data = json.dumps(rows, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return PAGE.replace("__DATA__", data)


if __name__ == "__main__":
    import argparse
    from passage_score import build_rows
    from passage_run import FOLDER
    parser = argparse.ArgumentParser()
    parser.add_argument('--folder', type=Path, default=FOLDER)
    parser.add_argument('--check', action='store_true', help='Compare the viewer without rewriting it')
    args = parser.parse_args()
    output = args.folder / "review.html"
    html = render(build_rows(args.folder))
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf8") != html:
            raise SystemExit('Stale viewer. Run python3 passage_view.py.')
        print('Verified the offline passage viewer.')
    else:
        output.write_text(html, encoding="utf8")
