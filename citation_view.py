"""Render two recorded citation strategies side by side in an offline HTML file."""
import json


def render(payload):
    """Keep raw responses as inert JSON, including literal HTML and script tags."""
    if any(r.get('scope', 'full') != 'full' for r in payload['rows']):
        raise ValueError('The viewer compares full contexts only')
    keys = {(r['method'], r['model'], r['condition'], r['id']) for r in payload['rows']}
    if not keys or len(keys) != len(payload['rows']):
        raise ValueError('Expected one result per search method, model, condition and question')
    data = json.dumps(payload, separators=(',', ':'), sort_keys=True, allow_nan=False)
    return PAGE.replace('__DATA__', data.replace('<', r'\u003c'))


PAGE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Compare citations · Second Brain</title>
<style>
:root{--ink:#1b3131;--dim:#516660;--line:#d7dfdb;--green:#175c50;--mint:#dff3e8}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:#f5f6f2;color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;overflow-wrap:anywhere}
.wrap{width:min(1100px,93%);margin:auto}
header{background:white;border-bottom:1px solid var(--line);padding:15px 0}
header strong{font-size:17px;letter-spacing:-.4px}
header span{margin-left:12px}
.line,.pager,label{display:flex;align-items:center;gap:9px}
.line{justify-content:space-between}
h1,h2,p,pre{margin:0}
h1,h2{font:500 35px/1.22 Georgia,serif;letter-spacing:-.7px}
h2{font-size:24px;margin:8px 0 12px}
.title{margin:20px 0 15px}
small,label,footer,header span{color:var(--dim);font-size:14px}
select,button{font:inherit;font-size:14px;font-weight:500;border:1px solid #bdcdc7;background:white;border-radius:7px;color:var(--ink);padding:8px 11px;cursor:pointer;min-height:38px;max-width:100%}
select:hover,button:hover{border-color:var(--green)}
button:disabled{opacity:.45;cursor:default}
summary{cursor:pointer;font-weight:600}
:focus-visible{outline:3px solid #8261ca;outline-offset:2px}
.twins{display:grid;grid-template-columns:1fr 1fr;gap:14px}
#runs{background:#173e39;color:white;border-radius:12px;padding:18px 22px;gap:40px}
#runs label{font-weight:700;color:white;font-size:16px}
#runs select,#chooser{flex:1}
#runs small{color:#d9ece6;display:block;margin-top:8px;font-size:13px;font-variant-numeric:tabular-nums}
nav{margin:17px 0}
#parser{margin:12px 0 0;display:flex;gap:10px;align-items:center}
#parser[hidden]{display:none}
#parser button{color:var(--green);flex-shrink:0}
#runs b{font-size:15px;display:block;margin-top:12px;font-weight:600}
#runs .pair{display:block;margin-top:3px;font-size:13px;color:#d9ece6}
#runs b,#runs .pair{font-variant-numeric:tabular-nums}
#chooser{width:230px}
section,article,#guide{background:white;border:1px solid var(--line);border-radius:12px;padding:18px 21px}
article,#guide,#notes{margin-top:14px}
.tag{display:inline-block;font-weight:600;border-radius:5px;font-size:13px;padding:3px 8px;background:#edf1ef;color:#465d55}
.yes{background:var(--mint);color:var(--green)}
.no{background:#ffede1;color:#8c3618}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.tags:empty{display:none}
.step{margin:10px 0;padding:9px 12px;border-left:3px solid var(--line);background:#f8faf8}
.step .tags{align-items:center;margin:0 0 5px}
.step p{white-space:pre-wrap}
.case{letter-spacing:.7px;text-transform:uppercase;font:600 12px/1.5 ui-monospace,monospace;color:var(--dim)}
.answer{display:block;font-size:19px;margin:12px 0 2px}
pre{margin:6px 0 0;padding:10px 12px;border-radius:6px;font:13px/1.55 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f7f5}
#notes details{border-top:1px solid var(--line);margin-top:12px;padding-top:12px}
summary .tag{margin-left:6px}
details p{max-width:85ch;margin-top:8px;color:#41544f}
footer{text-align:center;padding:18px 0 30px}
@media(max-width:730px){
 .twins{grid-template-columns:1fr;gap:0}
 #runs{gap:14px;padding:15px}
 .title,nav.line,#parser{flex-direction:column;align-items:stretch}
 select,button{min-height:42px}
 select{flex:1}
 h1{font-size:29px}h2{font-size:22px}
 section,article,#guide{padding:15px}
 header span{font-size:12px}
}
</style></head>
<body>
<header><div class="wrap"><strong>Second Brain</strong><span>Experiment 3</span></div></header>
<main class="wrap">
<div class="line title"><h1>Compare citations</h1><label>Search <select id="method"></select></label></div>
<div class="twins" id="runs">
 <div><label>A <select id="a" aria-label="Run A"></select></label><b id="bridgeA"></b><span id="scoresA" class="pair"></span></div>
 <div><label>B <select id="b" aria-label="Run B"></select></label><b id="bridgeB"></b><span id="scoresB" class="pair"></span></div>
</div>
<div id="parser" hidden><button id="switch" type="button"></button><small id="hint"></small></div>
<nav class="line" aria-label="Browse questions">
 <label>View <select id="filter"></select></label>
 <div class="pager">
  <button id="prev" aria-label="Previous question">←</button>
  <select id="chooser" aria-label="Question"></select>
  <button id="next" aria-label="Next question">→</button>
 </div>
</nav>
<div id="case" aria-live="polite"></div>
<details id="guide"><summary>How to read the comparison</summary>
<p>Scores cover the questions shared by both runs with full context. Filtering changes only the examples. Numbers in brackets are note ranks.</p>
<p><b>1.5B saved</b> uses the archived answers. <b>Direct</b> keeps the original output. <b>Replace with [1]</b> assigns the top note. <b>Fill with [1]</b> does so only when citations are missing. <b>Fill by span</b> fills a missing citation with the first ranked note whose body contains the normalized answer. These rules leave empty answers and UNKNOWN alone.</p>
<p><b>1.5B</b> and <b>3B</b> are fresh runs. <b>Direct</b> asks for bracketed citations. <b>Link first</b> asks for the link before the final fact. The order check requires both ranks in this sequence. Direct allows either order. <b>JSON list</b> asks for source ranks. <b>JSON steps</b> pairs each source with a supporting quote. <b>Unwrap list</b> and <b>Unwrap steps</b> reparse the same outputs after the run, allowing one outer Markdown fence, a single-object array or both.</p>
<p><b>ok</b> means the output parsed. <b>format</b> means the entire response was rejected. <b>invalid_id</b> means a cited rank was not visible.</p>
<p>Answer match compares normalized text. Complete citations include all required notes. An exact set also excludes extra references. A strict pass requires both the answer match and the exact set. For unanswerable questions only correct abstention counts.</p>
<p>Each step checks the quote against the cited note body and its reference sentences separately. The match preserves case and ignores whitespace differences. For answers containing an integer, the numeric check looks for the entire answer in a cited note, ignoring case and allowing simple number words. These extra checks leave the strict score unchanged. A match alone cannot establish whether a claim is true.</p>
</details>
<noscript>Enable JavaScript to compare the saved runs offline.</noscript>
<footer>Synthetic questions · Saved responses · Works offline</footer>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const $ = id => document.getElementById(id);
const {rows, notes} = JSON.parse($('data').textContent);
const params = new URLSearchParams(location.hash.slice(1));
const run = r => r.model + '/' + r.condition;
const methods = new Map([['graph_fusion', 'Hybrid search'], ['bm25', 'BM25']]);
const names = new Map([['direct','Direct'], ['rank1','Replace with [1]'], ['fill_first','Fill with [1]'],
  ['fill_span','Fill by span'], ['json_set','JSON list'], ['json_steps','JSON steps'],
  ['ordered','Link first'], ['unwrap_set','Unwrap list'], ['unwrap_steps','Unwrap steps']]);
const label = r => r.model + ' · ' + (names.get(r.condition) || r.condition);
const passed = r => r.gold.length ? r.grounded : r.abstain;
const unique = items => [...new Set(items)];
function el(tag, text, style) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (style) node.className = style;
  return node;
}
function options(id, entries, selected) {
  $(id).replaceChildren(...entries.map(([value,title]) => new Option(title,value,false,value===selected)));
}
function score(runs, metric, title) {
  const applicable = runs.filter(r => r[metric] != null);
  return applicable.length ? applicable.filter(r => r[metric]).length + '/' + applicable.length + ' ' + title : '';
}
function total(runs) {
  return [score(runs,'em','text match'), score(runs,'citation_complete','all cited'),
          score(runs,'grounded','strict pass'), score(runs,'abstain','abstention')].filter(Boolean).join(' · ');
}
const filters = [
  ['all','All questions',() => true],
  ['bridge','Two sources',([a]) => a.gold.length === 2],
  ['changed','Different citations',([a,b]) => a.cited.some(x => !b.cited.includes(x)) || b.cited.some(x => !a.cited.includes(x))],
  ['gain','Only B passes',([a,b]) => !passed(a) && passed(b)],
  ['loss','Only A passes',([a,b]) => passed(a) && !passed(b)],
  ['error','Matching text, citation error',pair => pair.some(r => r.em && !r.citations)],
  ['quote','Step quote mismatch',pair => pair.some(r => r.steps?.some(s => !s.in_note || !s.in_key))],
  ['number','Numeric answer missing',pair => pair.some(r => r.number_found === false)],
  ['status','Output issues',pair => pair.some(r => r.status !== 'ok')],
  ['unknown','Unanswerable',([a]) => !a.gold.length]
];
let current = params.get('case') || 'b23';
let visible = [];
function configure() {
  const records = rows.filter(r => r.method === $('method').value);
  const choices = new Map(records.map(r => [run(r),label(r)]));
  const first = $('a').value || params.get('a');
  const baseline = choices.has('1.5B/json_set') && choices.has('1.5B/json_steps')
    ? '1.5B/json_set' : run(records.find(r => r.condition === 'direct') || records[0]);
  options('a',[...choices],choices.has(first) ? first : baseline);
  const second = $('b').value || params.get('b');
  const other = records.filter(r => run(r) !== $('a').value);
  const model = records.find(r => run(r) === $('a').value).model;
  const preferred = other.find(r => r.model === model && r.condition === 'json_steps') || other[0] || records[0];
  options('b',[...choices],choices.has(second) ? second : run(preferred));
  compare();
}
function parserToggle() {
  const ids = ['a','b'];
  const restore = ids.some(id => $(id).value.includes('/unwrap_'));
  const replace = value => restore ? value.replace('/unwrap_','/json_') : value.replace('/json_','/unwrap_');
  const next = ids.map(id => replace($(id).value));
  const available = ids.every((id,i) => Array.from($(id).options).some(option => option.value === next[i]));
  $('parser').hidden = !available || ids.every((id,i) => $(id).value === next[i]);
  $('switch').textContent = restore ? 'Use strict JSON' : 'Allow JSON wrappers';
  $('hint').textContent = restore
    ? 'Exploratory reparse. Accept a Markdown fence or a single-object array. Both views use the same raw output.'
    : 'Strict JSON requires one bare object. Wrapped responses fail even when the answer inside is correct.';
  $('switch').onclick = () => { ids.forEach((id,i) => { $(id).value = next[i]; }); compare(); };
}
function compare() {
  parserToggle();
  const records = rows.filter(r => r.method === $('method').value);
  const right = new Map(records.filter(r => run(r) === $('b').value).map(r => [r.id,r]));
  const pairs = records.filter(r => run(r) === $('a').value && right.has(r.id)).map(r => [r,right.get(r.id)]);
  for (const [i,side] of ['A','B'].entries()) {
    const runs = pairs.map(p => p[i]);
    const subset = runs.filter(r => r.gold.length === 2);
    $('bridge'+side).textContent = score(subset,'grounded','two-source questions passed');
    $('scores'+side).textContent = total(runs);
  }
  const groups = filters.map(([value,title,test]) => [value,title,pairs.filter(test)]);
  const group = groups.find(g => g[0] === $('filter').value && g[2].length) || groups[0];
  options('filter',groups.map(([v,t,list]) => [v,t+' ('+list.length+')']),group[0]);
  for (const item of $('filter').options) item.disabled = !groups[item.index][2].length;
  visible = group[2];
  if (!visible.some(([a]) => a.id === current)) current = visible[0]?.[0].id;
  show();
}
function badge(name, ok) {
  return el('span',name + (ok?' ✓':' ✕'),ok?'tag yes':'tag no');
}
function result(r, side) {
  const box = el('article');
  const head = el('div',null,'line');
  head.append(el('strong',side + ' · ' + label(r)),el('span',r.status,'tag'+(r.status==='ok'?'':' no')));
  const checks = el('div',null,'tags');
  for (const [key,name] of [['em','Text match'],['citation_complete','All cited'],['citations','Exact set'],
                           ['grounded','Strict pass'],['abstain','Abstention']]) {
    if (r[key] != null) checks.append(badge(name,r[key]));
  }
  if (r.role_order != null) checks.append(badge('Link then fact',r.role_order));
  if (r.number_found != null) checks.append(badge('Numeric answer in cited note',r.number_found));
  box.append(head,el('strong',r.text || r.format_reason || '—','answer'),
             el('small',r.status === 'format' ? 'Response rejected before scoring' : 'Cited · '+(r.cited.join(', ') || 'None')),checks);
  for (const [i,s] of (r.steps || []).entries()) {
    const step = el('div',null,'step');
    const tags = el('div',null,'tags');
    tags.append(el('strong','Step '+(i+1)+' · '+s.note),badge('In note',s.in_note),badge('In one reference sentence',s.in_key));
    step.append(tags,el('p',s.claim));
    box.append(step);
  }
  const rule = r.model === '1.5B saved' && r.condition !== 'direct';
  box.append(el('small',rule ? 'Rule output' : 'Raw output'),el('pre',r.raw));
  return box;
}
function sources(a,b) {
  const box = el('section');
  box.id = 'notes';
  box.append(el('strong','Source notes'));
  for (const id of unique([...a.context,...b.context,...a.gold])) {
    const note = notes[id];
    const rank = r => r.context.includes(id) ? '['+(r.context.indexOf(id)+1)+']' : 'Outside context';
    const prefix = rank(a)===rank(b) ? rank(a) : 'A '+rank(a)+' · B '+rank(b);
    const entry = el('details');
    const title = el('summary',prefix+'  '+id+' · '+(note?.title || 'Note unavailable'));
    const required = a.gold.includes(id);
    if (required) title.append(el('span','Required','tag yes'));
    const cited = ['A','B'].filter((side,i) => [a,b][i].cited.includes(id));
    if (cited.length) title.append(el('span','Cited by '+cited.join(' + '),required?'tag':'tag no'));
    entry.open = required || cited.length > 0;
    entry.append(title,el('p',note?.body));
    box.append(entry);
  }
  return box;
}
function show() {
  const index = visible.findIndex(([a]) => a.id === current);
  options('chooser',visible.map(([a],i) => [a.id,a.id+' · '+(i===index ? (i+1)+' of '+visible.length : a.query)]),current);
  $('prev').disabled = $('next').disabled = visible.length < 2;
  $('chooser').disabled = $('filter').disabled = !visible.length;
  if (!visible.length) {
    $('case').replaceChildren(el('section','These runs have no questions in common.'));
    return;
  }
  const [a,b] = visible[index];
  const prompt = el('section');
  prompt.append(el('p',a.id+' · '+a.kind,'case'),el('h2',a.query),el('strong','Reference · '+a.answer),
                el('p',a.gold.length ? 'Required notes · '+a.gold.join(', ') : 'No supporting note'));
  const pair = el('div',null,'twins');
  pair.append(result(a,'A'),result(b,'B'));
  $('case').replaceChildren(prompt,pair,sources(a,b));
  try {
    const state = new URLSearchParams({case:current,method:a.method,a:run(a),b:run(b)});
    history.replaceState(null,'','#'+state);
  } catch {} // The file can still be used when local history changes are blocked.
}
function step(delta) {
  current = visible[($('chooser').selectedIndex + delta + visible.length) % visible.length][0].id;
  show();
}
options('method',unique(rows.map(r => r.method)).map(m => [m,methods.get(m)||m]),params.get('method') || 'graph_fusion');
$('method').onchange = configure;
$('a').onchange = $('b').onchange = $('filter').onchange = compare;
$('chooser').onchange = () => { current = $('chooser').value; show(); };
$('prev').onclick = () => step(-1);
$('next').onclick = () => step(1);
configure();
</script>
</body></html>
"""
