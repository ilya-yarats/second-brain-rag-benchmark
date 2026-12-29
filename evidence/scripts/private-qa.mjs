// Run in a local, offline copy only. Never print the sources, questions, model output or file names.
import { reader } from './qwen.mjs'
import { readNotes } from './read-notes.mjs'
import { noteCases } from '../web/notes.mjs'
import { index } from '../web/search.mjs'
import { messages, selectLines, verifyDraft } from '../web/answer.mjs'

async function main([weights, ...roots]) {
  if (!weights || !roots.length) throw Error()
  const model = await reader(weights)
  try {
    const { docs, rows, queries } = noteCases(await readNotes(roots))
    const run = index(rows)
    const counters = () => ({
      noLine: 0,
      attempted: 0,
      abstained: 0,
      format: 0,
      overlap: 0,
      negation: 0,
      numbers: 0,
      citation: 0,
      kept: 0,
      exact: 0,
      original: 0,
      failed: 0,
      ms: [],
    })
    const full = counters(),
      removed = counters()
    let found = 0,
      selected = 0
    for (const [question, id] of queries) {
      const { results } = run(question)
      if (results.slice(0, 5).some((hit) => hit.row.file === id)) found++
      for (const stats of [full, removed]) {
        const hits = stats === full ? results : results.filter((hit) => hit.row.file !== id)
        const source = selectLines(question, hits)[0]
        if (!source) {
          stats.noLine++
          continue
        }
        if (source.row.file === id && stats === full) selected++
        stats.attempted++
        const start = performance.now()
        let raw
        try {
          raw = await model.generate(messages(question, source))
        } catch {
          stats.failed++
          continue
        }
        stats.ms.push(performance.now() - start)
        const check = verifyDraft(raw, source)
        if (check.reason) {
          stats[check.reason]++
          continue
        }
        stats.kept++
        if (docs[source.row.file].text.split('\n')[source.line - 1]?.includes(source.quote))
          stats.exact++
        if (source.row.file === id) stats.original++
      }
    }
    for (const stats of [full, removed]) {
      const ms = stats.ms.sort((a, b) => a - b)
      stats.p50ms = Math.round(ms[Math.ceil(ms.length * 0.5) - 1] || 0)
      stats.p95ms = Math.round(ms[Math.ceil(ms.length * 0.95) - 1] || 0)
      delete stats.ms
    }
    console.log(
      JSON.stringify({ notes: docs.length, questions: queries.length, found, selected, full, removed }),
    )
  } finally {
    await model.close()
  }
}
main(process.argv.slice(2)).catch(() => {
  console.error('Unable to complete local evaluation.')
  process.exitCode = 1
})
