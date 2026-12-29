// Each target is a reference passage selected by a human reviewer.
// The search engine never receives target IDs or expected rankings.
import { readFile } from 'node:fs/promises'
import { encoder } from './vectors.mjs'
import { index, dot } from '../web/search.mjs'
import { examples } from '../web/examples.mjs'
import { anchors } from '../web/checks.mjs'
const web = new URL('../web/', import.meta.url)
const rows = JSON.parse(await readFile(new URL('sources.json', web), 'utf8'))
const run = index(rows)
const buf = await readFile(new URL('vectors.bin', web))
const vec = new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4)
const { embed } = await encoder()
console.log('Query | BM25 | Expanded | MiniLM rerank')
for (const [i, [, query]] of examples.entries()) {
  const [path, line] = anchors[i]
  function rank(results) {
    if (!path) return results.length ? 'unexpected result' : 'empty'
    const pos = results.findIndex(
      ({ row: r }) => r.path.endsWith(path) && r.start <= line && line <= r.end,
    )
    return pos < 0 ? 'miss' : pos + 1
  }
  const a = run(query, { baseline: true }).results
  const b = run(query).results
  const q = await embed(query)
  const c = b
    .slice(0, 14)
    .map((o) => ({
      ...o,
      score: 0.68 * o.score + 0.32 * dot(vec.subarray(o.i * 384, o.i * 384 + 384), q),
    }))
    .sort((x, y) => y.score - x.score || x.i - y.i)
  console.log([query, rank(a), rank(b), rank(c)].join(' | '))
}
