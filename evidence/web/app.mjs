import { answers } from './cited.mjs'
import { examples, jobs, walkthrough } from './examples.mjs'
import { index, dot, localRows } from './search.mjs'
import { readDocument } from './import.mjs'
import { checkPublic } from './checks.mjs'

const $ = (id) => document.getElementById(id)
const el = (tag, txt, cls) => {
  const node = document.createElement(tag)
  if (cls) node.className = cls
  if (txt != null) node.textContent = txt
  return node
}
function icon(id) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  const use = document.createElementNS(svg.namespaceURI, 'use')
  use.setAttribute('href', '#' + id)
  svg.append(use)
  return svg
}
function link(txt, url) {
  const a = el('a', txt)
  a.href = url
  a.target = '_blank'
  a.rel = 'noreferrer'
  a.append(' ', icon('arrow'))
  return a
}
function button(label, handler, cls = '') {
  const b = el('button', label, cls)
  b.type = 'button'
  b.onclick = handler
  return b
}
function show(title, ...items) {
  $('dialogTitle').textContent = title
  $('content').replaceChildren(...items.map((t) => (typeof t === 'string' ? el('p', t) : t)))
  $('dialog').showModal()
}
let worker
$('close').onclick = () => $('dialog').close()
$('dialog').onclose = () => {
  worker?.terminate()
  worker = null
  $('content').replaceChildren()
}
$('method').onclick = () =>
  show(
    'How it works',
    'Public code searches a selection from Apple Contacts Audit and Building a Second Brain. Each excerpt links to its exact revision. The job requirements come from three archived US postings. An employer may have closed the role.',
    'The first pass ranks words with BM25, character trigrams and a short list of related terms. “Approvals” can find “confirmation”. A word can also occur in a file path or a symbol. Read the source before deciding if it meets a requirement.',
    'Optional MiniLM reranking compares the query and candidate passages on this device. The English model downloads when enabled. In résumés, action verbs can give a passage a small ranking boost. It can change the order of results, including for the worse. It never supplies missing facts.',
    'For a question ending in ?, Qwen reads the question and one selected line. For a phrase or job requirement, it summarizes that line. The citation is fixed before generation. Select [1] to see the line in context. Numbers, negative wording, shared terms and quote location are checked. A real citation can still be irrelevant or misinterpreted.',
    'Recorded marks results generated earlier for the public examples. Generate locally loads the same Qwen2.5 0.5B model into this tab. The optional 429 MB download uses a fixed address on Hugging Face. A local Q4_0 GGUF also works. Model loading needs a recent browser with WebAssembly SIMD and enough free memory.',
    'My files replaces the public index. Select Markdown notes, text, code, DOCX or PDFs with selectable text. Each PDF page is processed separately. Page numbers refer to the file. Line numbers refer to extracted text.',
    'Search terms and files stay in memory. The host receives requests for static assets. A model download reveals your IP address to its host. Document data stays in this tab. Clear all or refresh the tab when finished.',
    link(
      'Read the method and limitations',
      'https://github.com/ilya-yarats/second-brain-rag-benchmark/tree/main/evidence',
    ),
  )
const cited = answers({ $, el, button, link, address })
window.addEventListener('pagehide', () => cited.reset(true))
const data = await fetch('./sources.json')
  .then((r) => {
    if (!r.ok) throw Error()
    return r.json()
  })
  .catch(() => [])
const publicIndex = index(data)
let local = false,
  files = [],
  rows = data,
  run = publicIndex,
  version = 0,
  task = 0,
  vectors,
  privateVectors = new Map(),
  queryLocal = '',
  queryPublic = examples[0][1]
const selected = () => examples.findIndex(([, q]) => q === $('q').value.trim())
const message = (s) => {
  $('notice').textContent = s
}
function byline() {
  const i = selected()
  for (const [j, b] of [...$('examples').children].entries()) b.setAttribute('aria-pressed', j === i)
  const job = i < 0 ? null : jobs[examples[i][0]]
  $('byline').replaceChildren(
    job
      ? link(job.employer + ' · Job listing', job.url)
      : !local && $('q').value === walkthrough
        ? 'Code walkthrough'
        : 'Only visible in this tab',
  )
}
$('tryQuestion').onclick = () => {
  $('q').value = walkthrough
  byline()
  search()
  if (innerWidth < 861) $('form').scrollIntoView({ block: 'nearest' })
}
for (const [n, q] of examples) {
  const b = button('', () => {
    $('q').value = q
    byline()
    search()
    if (innerWidth < 861) $('form').scrollIntoView({ block: 'nearest' })
  })
  b.append(el('small', jobs[n].employer), q)
  $('examples').append(b)
}
function scope() {
  $('public').setAttribute('aria-pressed', !local)
  $('local').setAttribute('aria-pressed', local)
  $('tryQuestion').hidden = local
  $('importBox').hidden = !local
  $('scope').textContent = local
    ? [
        files.length,
        files.length === 1 ? 'file ·' : 'files ·',
        rows.length,
        'passages in this tab',
      ].join(' ')
    : '2 repositories · ' + data.length + ' excerpts'
  if (!local && (files.length || queryLocal)) {
    $('scope').append(
      el('br'),
      button(
        'Clear local data from this tab',
        () => {
          files = []
          queryLocal = ''
          privateVectors.clear()
          scope()
        },
        'link',
      ),
    )
  }
  $('filelist').hidden = !local || !files.length
  $('filelist').querySelector('summary').textContent =
    files.length + (files.length === 1 ? ' file loaded' : ' files loaded')
  $('filelist')
    .querySelector('ul')
    .replaceChildren(...(local ? files : []).map((f) => el('li', f.name)))
  $('noteTest').hidden = !files.some((f) => f.raw)
  $('checks').textContent = local ? 'Test my notes' : 'Run retrieval checks'
  $('clear').disabled = !files.length && !$('q').value
}
function swap(toLocal) {
  if (local === toLocal) return
  task++
  if (local) cited.reset(true)
  if (local) queryLocal = $('q').value
  else queryPublic = $('q').value
  local = toLocal
  $('q').value = local ? queryLocal : queryPublic
  $('neural').checked = false
  rebuild()
}
function rebuild() {
  rows = local ? files.flatMap((f) => f.rows) : data
  run = local ? index(rows) : publicIndex
  privateVectors.clear()
  scope()
  byline()
  search()
}
$('public').onclick = () => swap(false)
$('local').onclick = () => swap(true)
$('clear').onclick = () => {
  cited.reset(true)
  task++
  files = []
  queryLocal = ''
  $('q').value = ''
  $('files').value = $('directory').value = ''
  $('filelist').open = false
  $('neural').checked = false
  rebuild()
}
const fileLimit = 1000,
  passageLimit = 6500
async function add(list) {
  const t = ++task
  message('Reading files in memory…')
  $('clear').disabled = false
  let skipped = 0,
    last = '',
    count = files.reduce((n, f) => n + f.rows.length, 0),
    added = []
  for (const file of list) {
    if (t !== task || !local) return
    if (files.length + added.length >= fileLimit || count >= passageLimit) {
      skipped = list.length - added.length
      break
    }
    try {
      const pages = await readDocument(file)
      if (t !== task || !local) return
      const name = file.name
      const passages = localRows(name, pages)
      if (!passages.length || count + passages.length > passageLimit) {
        skipped++
        continue
      }
      added.push({ name, rows: passages, raw: /\.md$/i.test(name) ? pages[0] : null })
      count += passages.length
    } catch (err) {
      skipped++
      last = err.message
    }
  }
  if (t !== task || !local) return
  files.push(...added)
  rebuild()
  if (skipped)
    message(
      skipped +
        ' files skipped. ' +
        (last || 'Limit of 1,000 files or 6,500 passages. Choose a smaller folder.'),
    )
  if (!list.length) message('No visible Markdown files found.')
}
$('files').onchange = (e) => {
  add([...e.target.files])
  e.target.value = ''
}
$('directory').onchange = (e) => {
  const list = [...e.target.files].filter(
    (f) =>
      /\.md$/i.test(f.name) &&
      !f.webkitRelativePath
        .split('/')
        .some((p) =>
          /^\.|^(?:node_modules|templates?|cache|vendor|trash|_system|_?private|assets)$/i.test(p),
        ),
  )
  add(list)
  e.target.value = ''
}
$('choose').onclick = () => $('files').click()
$('folder').onclick = () => $('directory').click()
$('paste').onclick = () => {
  const box = el('textarea')
  box.autocomplete = 'off'
  box.rows = 9
  box.maxLength = 200000
  box.spellcheck = false
  box.placeholder = 'Paste a document to search…'
  const ok = button(
    'Use this text',
    () => {
      if (!box.value.trim()) return
      add([new File([box.value], 'Pasted document ' + (files.length + 1) + '.txt')])
      $('dialog').close()
    },
    'action',
  )
  show('Add a document', box, ok)
  box.focus()
}
function address(r) {
  return (
    'https://github.com/ilya-yarats/' +
    r.repo +
    '/blob/' +
    r.rev +
    '/' +
    r.path +
    '#L' +
    r.start +
    '-L' +
    r.end
  )
}
function highlighted(text, terms) {
  const span = el('span')
  for (const part of text.split(/([\p{L}\p{N}]+)/gu)) {
    if (terms.has(part.toLowerCase())) span.append(el('mark', part))
    else span.append(part)
  }
  return span
}
function card(hit, position) {
  const r = hit.row,
    code = r.path && /\.(py|yml)$/.test(r.path)
  const block = el('article'),
    caption = el('span', null, 'caption')
  const file = r.path?.split('/').pop() || r.file
  const line =
    (r.page && /\.pdf$/i.test(file) ? 'Page ' + r.page + ' · ' : '') + 'Lines ' + r.start + '–' + r.end
  caption.append(r.title || file, el('small', r.path ? r.repo + ' / ' + file + ' · ' + line : line))
  const top = el('button', null, 'cap'),
    exp = el('span', '+', 'exp')
  top.append(el('span', String(position + 1).padStart(2, '0'), 'rank'), caption, exp)
  const detail = el('div')
  const text = el(code ? 'pre' : 'div', null, code ? '' : 'snippet')
  const terms = new Set([...hit.exact, ...hit.via.map((x) => x[1])])
  const lines = r.text.split('\n')
  const indent = code ? Math.min(...lines.filter((l) => l.trim()).map((l) => l.search(/\S/))) : 0
  lines.forEach((l, k) => {
    const row = el('div', null, 'row')
    row.append(el('i', r.start + k), highlighted(l.slice(indent) || ' ', terms))
    text.append(row)
  })
  const foot = el('div', null, 'base')
  const related = [...new Set(hit.via.map(([w, s]) => w + ' → ' + s))]
  const hint = related.length
    ? related.slice(0, 3).join(' · ')
    : hit.exact.length
      ? 'Words in source or path · ' + hit.exact.slice(0, 5).join(', ')
      : 'Similar spelling'
  foot.append(el('small', hint))
  const clip = button(r.path ? 'Copy link' : 'Copy excerpt', async () => {
    const value = r.path ? address(r) : r.text
    try {
      await navigator.clipboard.writeText(value)
      clip.textContent = 'Copied'
    } catch {
      const area = el('textarea')
      area.value = value
      area.readOnly = true
      show('Copy manually', area)
      area.select()
    }
  })
  clip.prepend(icon('copy'), ' ')
  foot.append(clip)
  if (r.path) foot.append(link('View on GitHub', address(r)))
  detail.append(text, foot)
  function expand(open) {
    detail.hidden = !open
    top.setAttribute('aria-expanded', open)
    exp.textContent = open ? '−' : '+'
  }
  top.onclick = () => expand(detail.hidden)
  expand(position === 0)
  block.append(top, detail)
  return block
}
function hint(title, text) {
  const box = el('div', null, 'empty')
  box.append(el('strong', title), text)
  $('hits').replaceChildren(box)
}
async function search() {
  cited.reset()
  const v = ++version
  message('')
  const q = $('q').value.trim()
  $('hits').replaceChildren()
  $('summary').replaceChildren()
  $('trace').replaceChildren()
  $('trace').parentElement.hidden = true
  $('count').textContent = 'Source matches'
  if (!rows.length)
    return hint(
      'Add your own documents',
      'Search a résumé, your notes or project files without uploading them. You can also select a requirement on the left.',
    )
  if (!q) return hint('Ready to search', 'Type a question or select a requirement.')
  const t = performance.now()
  let result = run(q)
  const took = performance.now() - t
  let mode = 'BM25 + term expansion + character trigrams'
  const candidates = result.results.slice(0, 14)
  if ($('neural').checked && candidates.length) {
    message('Loading the local model and comparing passages…')
    try {
      const { embed, input } = await import('./embed.mjs')
      if (v !== version) return
      if (!local && !vectors) {
        vectors = new Float32Array(await (await fetch('./vectors.bin')).arrayBuffer())
        if (vectors.length !== data.length * 384) throw Error()
      }
      const query = await embed(q)
      const sims = new Map()
      for (const item of candidates) {
        if (v !== version) return
        let vec = local ? privateVectors.get(item.i) : vectors.subarray(item.i * 384, item.i * 384 + 384)
        if (!vec) {
          vec = await embed(input(item.row))
          if (v !== version) return
          privateVectors.set(item.i, vec)
        }
        sims.set(item.i, dot(vec, query))
      }
      if (v !== version) return
      result.results = candidates
        .map((o) => ({ ...o, score: 0.68 * o.score + 0.32 * sims.get(o.i) }))
        .sort((a, b) => b.score - a.score || a.i - b.i)
      mode += ' + MiniLM on ' + candidates.length + ' candidates'
      $('size').textContent = 'Ready'
      message('')
    } catch {
      if (v !== version) return
      $('neural').checked = false
      message('The local model could not load. Showing lexical results.')
    }
  }
  const { results, anchor, related, missing } = result
  const top = results.slice(0, 5)
  const total = performance.now() - t
  $('trace').parentElement.hidden = false
  $('traceTitle').textContent =
    'Search details · ' + rows.length + ' passages · ' + total.toFixed(1) + ' ms'
  $('trace').append(
    el('p', mode + '. Up to 64 unique search terms. Word matches include paths and symbols.'),
    el(
      'p',
      'Lexical ranking took ' +
        took.toFixed(1) +
        ' ms. Total includes model loading when enabled. File import, indexing and rendering are excluded.',
    ),
  )
  function summary(label, arr, cls) {
    if (!arr.length) return
    const p = el('p', null, cls)
    p.append(el('span', label), el('em', arr.join(' · ')))
    $('summary').append(p)
  }
  if (!top.length)
    return hint(
      'No matching passage',
      'Try a shorter phrase or another source. An empty search only describes the selected files.',
    )
  summary('Exact words', anchor)
  summary('Related words', related)
  summary('Missing words', missing, 'missing')
  $('count').textContent = top.length === 1 ? '1 passage' : 'Top ' + top.length + ' passages'
  $('summary').append(
    el('p', 'Word matches can refer to different things. Check the lines below.', 'fine'),
  )
  $('hits').replaceChildren(...top.map(card))
  cited.render(q, top, local)
}
$('form').onsubmit = (e) => {
  e.preventDefault()
  search()
}
$('q').oninput = () => {
  cited.reset()
  version++
  byline()
  message('')
  $('hits').replaceChildren()
  $('summary').replaceChildren()
  $('trace').parentElement.hidden = true
  $('count').textContent = 'Source matches'
  $('clear').disabled = false
}
$('q').onkeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    search()
  }
}
$('neural').onchange = search
$('noteTest').onclick = () => $('checks').click()
$('checks').onclick = () => {
  if (!local) {
    const cases = checkPublic(data)
    show(
      'Retrieval checks',
      cases.filter((t) => t.found).length +
        ' of ' +
        cases.length +
        ' checks passed. These are regression cases from the visible examples. Each checks for a reference in the top three or an empty result. They do not measure job fit.',
      ...cases.map((t) => {
        const p = el('p')
        p.append(el('strong', (t.found ? 'Pass' : 'Miss') + ' · ' + t.q), el('br'), t.why)
        return p
      }),
    )
    return
  }
  const notes = files.filter((f) => f.raw).map((f) => f.raw)
  if (!notes.length)
    return show(
      'Test my notes',
      'Add Markdown files with questions already in them. The test removes all question lines, then ranks the source note for one existing question per note.',
    )
  show('Test my notes', 'Testing local Markdown documents in memory…')
  worker = new Worker('./worker.mjs', { type: 'module' })
  worker.onerror = () => {
    $('content').textContent = 'The local check could not run. Try a smaller folder.'
  }
  worker.onmessage = ({ data: r }) => {
    const line = (name, o) =>
      el(
        'p',
        name +
          ' · original note ranked first ' +
          o.top1 +
          '/' +
          r.questions +
          ' times, in the top five ' +
          o.top5 +
          '/' +
          r.questions +
          ' times.',
      )
    $('content').replaceChildren(
      el(
        'p',
        r.scanned +
          ' Markdown files · ' +
          r.indexed +
          ' distinct eligible notes · ' +
          r.questions +
          ' questions.',
      ),
    )
    if (r.questions) $('content').append(line('BM25', r.bm25), line('Expanded search', r.expanded))
    $('content').append(
      el(
        'p',
        'One existing question per note. The index excludes questions, headings, filenames and link markup. Notes need at least 15 searchable words. This measures whether search can recover the original note. Answer quality is untested.',
      ),
    )
    worker.terminate()
    worker = null
  }
  worker.postMessage(notes)
}
$('q').value = queryPublic
scope()
byline()
search()

if (!data.length) {
  swap(true)
  $('public').disabled = true
  message('Public index unavailable. Reload to retry or search your own files.')
}
