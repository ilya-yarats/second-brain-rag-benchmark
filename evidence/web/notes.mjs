import { words, index, localRows } from './search.mjs'
const norm = (s) =>
  s
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim()
const clean = (s) =>
  s
    .replace(/!?\[[^\]]*\]\([^)]*\)|!?\[\[[^\]]+\]\]|https?:\/\/\S+|\b\S+@\S+\b/g, ' ')
    .replace(/^[#>*\s+-]+/, '')
    .trim()

export function noteCases(records) {
  const docs = [],
    seen = new Set(),
    counts = new Map(),
    rows = []
  let scanned = 0
  for (const rawText of records) {
    scanned++
    const raw = rawText
      .replace(/\r/g, '')
      .replace(/^---\n[\s\S]*?\n---(?:\n|$)/, '')
      .replace(/```[\s\S]*?```/g, ' ')
    const qs = [],
      body = []
    for (const line of raw.split('\n')) {
      const t = clean(line)
      if (t.includes('?')) {
        if (t.endsWith('?') && t.length >= 20 && t.length <= 280 && words(t).length >= 3) qs.push(t)
      } else if (t && !line.trim().startsWith('#')) body.push(t)
    }
    const text = body.join('\n'),
      key = norm(text)
    if (words(text).length < 15 || seen.has(key)) continue
    seen.add(key)
    docs.push({ text, qs: [...new Set(qs)] })
    for (const q of new Set(qs.map(norm))) counts.set(q, (counts.get(q) || 0) + 1)
  }
  const all = [...seen].join('\n')
  const queries = []
  docs.forEach(({ text, qs }, id) => {
    rows.push(...localRows(id, [text]))
    const eligible = qs.filter((q) => counts.get(norm(q)) === 1 && !all.includes(norm(q)))
    // Limit repeated topics. Earliest eligible original question per note.
    if (eligible.length) queries.push([eligible[0], id])
  })
  return { scanned, docs, rows, queries }
}

export function checkNotes(records) {
  const { scanned, docs, rows, queries } = noteCases(records)
  const run = index(rows)
  const report = { scanned, indexed: docs.length, passages: rows.length, questions: queries.length }
  for (const baseline of [true, false]) {
    let top1 = 0,
      top5 = 0,
      rr = 0,
      ms = []
    for (const [q, id] of queries) {
      const t = performance.now()
      const ranked = [...new Set(run(q, { baseline }).results.map((s) => s.row.file))]
      ms.push(performance.now() - t)
      const r = ranked.indexOf(id) + 1
      if (r) {
        top1 += +(r === 1)
        top5 += +(r <= 5)
        rr += 1 / r
      }
    }
    report[baseline ? 'bm25' : 'expanded'] = {
      top1,
      top5,
      mrr: queries.length ? +(rr / queries.length).toFixed(3) : null,
      p95ms: queries.length
        ? +ms.sort((a, b) => a - b)[Math.ceil(0.95 * ms.length) - 1].toFixed(2)
        : null,
    }
  }
  return report
}
