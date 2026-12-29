// BM25 for exact matches, a second channel for spelling and inflection, optional
// local MiniLM. Relevance is a navigation aid, never a claim of competence.
const stop = new Set(
  (
    'a also an and are as at be before building by can data did do does end etc experience fluency for from get has have how i if in into is it least me modern must my of on or over such than that the their they this through to under using was what when where which why will with within working you your ' +
    'без бы вот все где да для до его если есть еще же за и из или их как какое какой когда кому кто ли либо мне можно мы на надо не нужно он от по после при про такое тебя чего чем что это'
  ).split(/\s+/),
)
export const words = (s) =>
  (
    s
      .normalize('NFKC')
      .toLowerCase()
      .replace(/ё/g, 'е')
      .match(/[\p{L}\p{N}]+(?:[+#]{1,2})?/gu) || []
  ).filter((w) => w.length > 1 && !stop.has(w))
const unique = (a) => [...new Set(a)]
const tri = (word) =>
  word.length < 5 ? [word] : Array.from({ length: word.length - 2 }, (_, i) => word.slice(i, i + 3))
const channels = {
  mcp: ['jsonrpc', 'protocolversion'],
  tools: ['tool', 'tools/call'],
  // Broad, explicitly marked vocabulary expansion. Never counts as literal.
  approval: ['confirmation', 'confirmed', 'approve', 'consent', 'authorisation', 'authorization'],
  approvals: ['confirmation', 'confirmed', 'approve', 'consent', 'authorization'],
  confirmation: ['confirm', 'approved', 'approval', 'confirmed'],
  human: ['user', 'manual'],
  servers: ['server'],
  tests: ['test', 'pytest', 'unittest'],
  undo: ['rollback', 'revert'],
  rollback: ['undo', 'revert'],
  undoing: ['rollback', 'undo'],
  privacy: ['private', 'local'],
  permissions: ['permission', 'access'],
  retries: ['retry'],
  services: ['service'],
  documents: ['document'],
  agents: ['agent'],
  endpoints: ['endpoint'],
  api: ['apis'],
  apis: ['api'],
  logs: ['logging'],
  db: ['database', 'sqlite', 'postgresql'],
  postgres: ['postgresql'],
  postgresql: ['postgres'],
}
const terms = (w) => (Object.hasOwn(channels, w) ? channels[w] : [])
// Resume headings and skill inventories often outrank descriptions because
// they are shorter. Prefer a passage with an action for imported PDFs.
function contribution(row) {
  return (
    row.file &&
    /\.(?:pdf|docx)$/i.test(row.file) &&
    /\b(?:built|implemented|developed|designed|integrated|connected|wrote|deployed|debugged|maintained|migrated|automated|led|tested|created|shipped|operated|measured)\b/i.test(
      row.text,
    )
  )
}
function counter(xs) {
  const m = new Map()
  for (const x of xs) m.set(x, (m.get(x) || 0) + 1)
  return m
}
function scorer(lines) {
  const items = lines.map((line) => ({ len: line.length, tf: counter(line) }))
  const avg = lines.reduce((n, l) => n + l.length, 0) / lines.length || 1
  const df = counter(items.flatMap((it) => [...it.tf.keys()]))
  return (q) => {
    const weighted = [...q]
      .filter(([w]) => df.has(w))
      .map(([w, b]) => [w, b * Math.log(1 + (lines.length - df.get(w) + 0.5) / (df.get(w) + 0.5))])
    return items.map(({ tf, len }) =>
      weighted.reduce((sum, [t, weight]) => {
        const f = tf.get(t) || 0
        return sum + (weight * 2.2 * f) / (f + 1.2 * (0.25 + (0.75 * len) / avg))
      }, 0),
    )
  }
}
function norm(xs) {
  const peak = Math.max(0.00001, ...xs)
  return xs.map((s) => s / peak)
}
export function index(rows) {
  const bodies = rows.map((row) => words(row.text))
  const full = rows.map((row, i) => [...bodies[i], ...words(row.title || ''), ...words(row.path || '')])
  const lex = scorer(full),
    grams = scorer(full.map((d) => d.flatMap(tri)))
  const vocab = new Set(full.flat())
  return (query, { baseline = false } = {}) => {
    const q = unique(words(query)).slice(0, 64)
    const expanded = new Map(q.map((t) => [t, 1]))
    if (!baseline)
      for (const w of q) for (const t of terms(w)) if (!expanded.has(t)) expanded.set(t, 0.64)
    const bm = norm(lex(expanded))
    const chars = baseline ? [] : norm(grams(new Map(unique(q.flatMap(tri)).map((t) => [t, 1]))))
    const anchor = q.filter((w) => vocab.has(w))
    const related = q.filter((w) => !vocab.has(w) && terms(w).some((k) => vocab.has(k)))
    const missing = q.filter((w) => !anchor.includes(w) && !related.includes(w))
    const results = []
    for (let i = 0; i < rows.length; i++) {
      const exact = q.filter((w) => full[i].includes(w))
      const via = q.flatMap((w) =>
        terms(w)
          .filter((z) => bodies[i].includes(z))
          .map((z) => [w, z]),
      )
      const evidence = unique([...exact, ...via.map(([w]) => w)]).length
      if (
        !q.length ||
        (!bm[i] && (baseline || !q.some((t) => t.length >= 5 && /[а-я]/i.test(t)) || chars[i] < 0.48))
      )
        continue
      const score = baseline
        ? bm[i]
        : 0.65 * bm[i] +
          0.13 * chars[i] +
          (0.22 * evidence) / q.length +
          (contribution(rows[i]) ? 0.16 : 0)
      results.push({ i, row: rows[i], exact, via, score })
    }
    results.sort((a, b) => b.score - a.score || a.i - b.i)
    return { results, anchor, related, missing }
  }
}
export function dot(a, b) {
  let s = 0
  for (let i = 0; i < a.length; i++) s += a[i] * b[i]
  return s
}
export function localRows(name, pages) {
  const rows = []
  for (const [j, page] of pages.entries()) {
    const lines = page.split(/\r?\n/)
    let start = 0,
      buf = []
    const flush = () => {
      const text = buf.join('\n').trim()
      if (text)
        rows.push({ file: name, page: j + 1, start: start + 1, end: start + buf.length, text, title: '' })
      buf = []
    }
    for (let k = 0; k < lines.length; k++) {
      const line = lines[k]
      if (line.length > 700) {
        flush()
        for (const part of line.match(/.{1,660}(?:\s+|$)|.{1,660}/gu) || []) {
          if (part.trim())
            rows.push({ file: name, page: j + 1, start: k + 1, end: k + 1, text: part, title: '' })
        }
        continue
      }
      if (buf.length && (!line.trim() || buf.length >= 8 || buf.join('\n').length + line.length > 760))
        flush()
      if (!buf.length) start = k
      if (line.trim()) buf.push(line)
    }
    flush()
  }
  return rows
}
