// A saved run is immutable. A reviewer's proposed citations live only in this tab.
type Method = 'bm25' | 'graph_fusion'
interface Run {
  output: string
  answer: string
  context: string[]
  cited: string[]
  exact: boolean
  sourceMatch: boolean
}
interface Item extends Record<Method, Run> {
  id: string
  kind: string
  query: string
  answer: string
  gold: string[]
}
interface Payload {
  notes: Record<string, { title: string; body: string }>
  cases: Item[]
}

const el = (id: string) => document.getElementById(id)!
const select = (id: string) => el(id) as HTMLSelectElement
const data: Payload = JSON.parse(el('data').textContent!)
const text = (s: string) =>
  s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
const ids = (items: string[]) => items.map(text).join(', ')
const answerable = data.cases.filter((c) => c.gold.length)
const unknown = data.cases.filter((c) => !c.gold.length)
const complete = (c: Item) => c.gold.every((id) => c[method].context.includes(id))
const allCited = (c: Item) => c.gold.every((id) => c[method].cited.includes(id))
const pass = (c: Item) => c[method].exact && c[method].sourceMatch
const filters = () => ({
  'All questions': data.cases,
  'Matching answer, citation error': answerable.filter(
    (c) => c[method].exact && !c[method].sourceMatch,
  ),
  'All cited, text differs': answerable.filter(
    (c) => allCited(c) && !c[method].exact,
  ),
  'Two sources required': answerable.filter((c) => c.gold.length === 2),
  'Missing context': answerable.filter((c) => !complete(c)),
  'Answer mismatch': answerable.filter((c) => !c[method].exact),
  'Answer + sources correct': answerable.filter(pass),
  Unanswerable: unknown,
})
const options = (target: string, entries: [string, string][], value: string) => {
  select(target).replaceChildren(
    ...entries.map(([key, label]) => new Option(label, key, false, key === value)),
  )
}
const initial = new URLSearchParams(location.hash.substring(1))
let method: Method = initial.get('method') === 'bm25' ? 'bm25' : 'graph_fusion'
let current =
  data.cases.find((c) => c.id === initial.get('case')) ?? data.cases.find((c) => c.id === 'b23')!
let visible = data.cases
let proposed = new Set<string>()

function metrics() {
  const stat = (name: string, n: number, total: number) =>
    '<div class="stat"><b>' +
    n +
    '</b><span> / ' +
    total +
    '</span><small>' +
    name +
    '</small><div class="scale"><i style="width:' +
    (n * 100) / total +
    '%"></i></div></div>'
  el('stats').innerHTML =
    stat('Evidence retrieved', answerable.filter(complete).length, answerable.length) +
    stat('Answer match', answerable.filter((c) => c[method].exact).length, answerable.length) +
    stat('All required notes cited', answerable.filter(allCited).length, answerable.length) +
    stat('Strict pass', answerable.filter(pass).length, answerable.length) +
    stat('Correct abstention', unknown.filter(pass).length, unknown.length)
}

function interpretation(c: Item): [string, string] {
  const r = c[method]
  if (!c.gold.length)
    return [
      pass(c) ? 'Correct abstention' : 'Abstention failed',
      'The notes do not establish the answer. The required response is UNKNOWN without a citation.',
    ]
  if (!complete(c))
    return [
      'Retrieval gap',
      'The top five left out ' +
        ids(c.gold.filter((id) => !r.context.includes(id))) +
        '. The reader could not cite every required note.',
    ]
  if (pass(c))
    return [
      'Answer and citations match',
      'The saved response matches the reference text and the full set of required notes.',
    ]
  if (!r.exact)
    return [
      'Answer differs from the label',
      r.sourceMatch
        ? 'The source set matches. Check the wording, units and numeric formatting before deciding whether the meaning differs.'
        : 'The five notes included the required evidence. Both the answer text and the citation set differ from the reference.',
    ]
  const missing = c.gold.filter((id) => !r.cited.includes(id))
  const extra = r.cited.filter((id) => !c.gold.includes(id))
  return [
    'Right answer, ' +
      (!r.cited.length ? 'no citations' : extra.length ? 'wrong source' : 'incomplete citations'),
    'All required notes reached the reader. ' +
      (extra.length ? 'It cited ' + ids(extra) + ' outside the reference set. ' : '') +
      (missing.length ? 'Missing from the answer: ' + ids(missing) + '.' : ''),
  ]
}

function sourceNote(id: string): string {
  const r = current[method]
  const index = r.context.indexOf(id)
  const cited = r.cited.includes(id)
  const needed = current.gold.includes(id)
  const outside = index < 0
  const note = data.notes[id]
  const tag = outside
    ? 'Not retrieved'
    : needed
      ? cited
        ? 'Required · cited'
        : 'Required · missed'
      : cited
        ? 'Cited · outside reference'
        : 'Other context'
  const badge = outside || (cited && !needed) ? 'issue' : needed ? 'ok' : ''
  const style = badge === 'issue' ? 'wrong' : needed ? 'need' : ''
  const body = text(note.body)
  const answer = text(current.answer)
  const pos = needed ? body.toLowerCase().indexOf(answer.toLowerCase()) : -1
  const marked =
    pos < 0
      ? body
      : body.slice(0, pos) +
        '<mark>' +
        body.slice(pos, pos + answer.length) +
        '</mark>' +
        body.slice(pos + answer.length)
  return (
    '<details class="note ' +
    style +
    '"' +
    (needed || cited ? ' open' : '') +
    '><summary><span class="rank">' +
    (outside ? '—' : '[' + (index + 1) + ']') +
    '</span><span>' +
    text(note.title) +
    '<span class="tag"><span class="caps">' +
    text(id) +
    '</span><span class="status ' +
    badge +
    '">' +
    tag +
    '</span></span></span></summary><p>' +
    marked +
    '</p></details>'
  )
}

function checkProposal() {
  const r = current[method]
  const matches =
    current.gold.length === proposed.size && current.gold.every((id) => proposed.has(id))
  const same = r.cited.length === proposed.size && r.cited.every((id) => proposed.has(id))
  r.context.forEach((id, i) => el('n' + i).setAttribute('aria-pressed', String(proposed.has(id))))
  const result = !matches
    ? !complete(current)
      ? 'Missing note outside top five'
      : current.gold.length && current.gold.every((id) => proposed.has(id))
        ? 'All required notes cited, plus extras'
        : 'Source set differs'
    : r.exact
      ? 'Answer and sources match'
      : 'Sources match, answer still differs'
  el('verdict').innerHTML =
    (same ? 'Saved' : 'Trial') +
    ' &nbsp; <span class="status ' +
    (matches && r.exact ? 'ok' : 'issue') +
    '">' +
    result +
    '</span>'
  ;(el('reset') as HTMLButtonElement).disabled = same
}

function show() {
  const c = current
  const r = c[method]
  const [heading, description] = interpretation(c)
  const counter = visible.indexOf(c) + 1 + ' of ' + visible.length
  options(
    'case',
    visible.map((item, i) => [
      item.id,
      item.id === c.id ? item.id + ' · ' + counter : item.id + ' · ' + item.query.slice(0, 43),
    ]),
    c.id,
  )
  for (const id of ['prev', 'next']) (el(id) as HTMLButtonElement).disabled = visible.length < 2
  const value = (name: string, s: string, refs: string) =>
    '<div><div class="caps">' +
    name +
    '</div><strong>' +
    text(s) +
    '</strong><small>' +
    refs +
    '</small></div>'
  el('sample').innerHTML =
    '<div class="caps">' +
    text(c.id + '  /  ' + c.kind) +
    '</div><h2 class="question">' +
    text(c.query) +
    '</h2><div class="pair">' +
    value('Model output', r.output, ids(r.cited) || 'No citation') +
    value('Reference', c.answer, ids(c.gold) || 'No source') +
    '</div><div class="detail"><h3>' +
    heading +
    '</h3><p>' +
    description +
    '</p></div>'
  el('notes').innerHTML = [...new Set([...r.context, ...c.gold])].map(sourceNote).join('')
  proposed = new Set(r.cited)
  el('choices').replaceChildren(
    ...r.context.map((id, i) => {
      const button = document.createElement('button')
      button.id = 'n' + i
      button.textContent = '[' + (i + 1) + ']'
      button.setAttribute('aria-label', 'Cite [' + (i + 1) + '] ' + id)
      button.onclick = () => {
        if (proposed.has(id)) proposed.delete(id)
        else proposed.add(id)
        checkProposal()
      }
      return button
    }),
  )
  checkProposal()
  // A local file may disallow history changes. Navigation does not depend on the URL.
  try {
    history.replaceState(null, '', '#case=' + encodeURIComponent(c.id) + '&method=' + method)
  } catch {}
}

function configure() {
  const groups = filters()
  const key = (select('group').value || 'All questions') as keyof typeof groups
  options(
    'group',
    Object.entries(groups).map(([k, items]) => [k, k + ' (' + items.length + ')']),
    key,
  )
  visible = groups[key]
  if (!visible.length) {
    select('group').value = 'All questions'
    visible = data.cases
  }
  if (!visible.includes(current)) current = visible[0]
  metrics()
  show()
}
for (const m of ['bm25', 'graph_fusion'] as const) {
  el(m).onclick = () => {
    if (method === m) return
    method = m
    for (const id of ['bm25', 'graph_fusion'])
      el(id).setAttribute('aria-pressed', String(method === id))
    // Never silently jump to another question when a method changes the verdict.
    if (!filters()[select('group').value as keyof ReturnType<typeof filters>].includes(current))
      select('group').value = 'All questions'
    configure()
  }
  el(m).setAttribute('aria-pressed', String(m === method))
}
el('group').onchange = configure
el('case').onchange = () => {
  current = visible[select('case').selectedIndex]
  show()
}
const step = (delta: number) => {
  current = visible[(visible.indexOf(current) + delta + visible.length) % visible.length]
  show()
}
el('prev').onclick = () => step(-1)
el('next').onclick = () => step(1)
el('reset').onclick = () => {
  proposed = new Set(current[method].cited)
  checkProposal()
}
el('help').onclick = () => (el('guide') as HTMLDialogElement).showModal()
configure()
