import { readFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import { checkPublic } from '../web/checks.mjs'
import { index, localRows } from '../web/search.mjs'
import { examples } from '../web/examples.mjs'
const web = new URL('../web/', import.meta.url)
const raw = await readFile(new URL('sources.json', web))
const rows = JSON.parse(raw)
const bytes = await readFile(new URL('vectors.bin', web))
assert.equal(
  createHash('sha256').update(raw).digest('hex'),
  'f1ff1863a56404672cb378dcd2daef581f84ec22361651c45c9435886e5f09cf',
)
assert.equal(
  createHash('sha256').update(bytes).digest('hex'),
  '8d37e6234b30afcb5fc92664f7ec4c014b1a46feedb4c8c4ed61fd043a9e0aa6',
)
assert.equal(bytes.length, rows.length * 384 * 4)
assert.equal(new Set(rows.map((d) => d.repo + '/' + d.path)).size, 15)
const allowed = new Set(['apple-contacts-audit', 'building-a-second-brain'])
for (const [i, d] of rows.entries()) {
  assert(allowed.has(d.repo))
  assert.match(d.rev, /^[a-f0-9]{40}$/)
  assert.equal(d.end - d.start + 1, d.text.split('\n').length)
  const norm = Math.hypot(...Array.from({ length: 384 }, (_, j) => bytes.readFloatLE((i * 384 + j) * 4)))
  assert(Math.abs(1 - norm) < 0.0001)
  assert.doesNotMatch(
    d.text,
    /\b\S+@\S+\.\w+|\/Users\/|\/home\/|[A-Z]:\\Users\\|BEGIN PRIVATE KEY|\b(?:Mossrelay|Thistle|Kelp Brocade)\b/i,
  )
}
const checks = checkPublic(rows)
for (const c of checks) assert(c.found, c.q)
const run = index(rows)
assert.deepEqual(run('').results, [])
for (const [, query] of examples) for (const { row } of run(query).results) assert(rows.includes(row))
const passages = localRows(
  'README.md',
  rows.slice(0, 5).map((r) => r.text),
)
assert.equal(passages[0].page, 1)
assert.equal(passages.at(-1).page, 5)
assert(passages.every((r) => rows[r.page - 1].text.includes(r.text)))
console.log(
  rows.length + ' real excerpts and vectors verified. ' + checks.length + ' public checks passed.',
)
