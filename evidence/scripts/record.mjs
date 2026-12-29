// This script cannot load a vault. It reads the checked public code and the archived queries plus a public code walkthrough.
import { readFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { examples, walkthrough } from '../web/examples.mjs'
import { index } from '../web/search.mjs'
import { messages, selectLines, verifyDraft } from '../web/answer.mjs'
import { reader } from './qwen.mjs'

const raw = await readFile(new URL('../web/sources.json', import.meta.url))
if (
  createHash('sha256').update(raw).digest('hex') !==
  'f1ff1863a56404672cb378dcd2daef581f84ec22361651c45c9435886e5f09cf'
)
  throw Error('Unexpected index')
const run = index(JSON.parse(raw))
const model = await reader(process.argv[2])
const results = []
try {
  for (const [, query] of [...examples, [null, walkthrough]]) {
    const source = selectLines(query, run(query).results)[0]
    if (!source) continue
    const raw = await model.generate(messages(query, source))
    const { claim, reason } = verifyDraft(raw, source)
    const { repo, rev, path } = source.row
    results.push({ query, repo, rev, path, line: source.line, quote: source.quote, claim, reason })
  }
} finally {
  await model.close()
}
console.log(
  '// Recorded local Qwen2.5-0.5B outputs for public examples only. Rebuild with scripts/record.mjs.\nexport const recorded = ' +
    JSON.stringify(results, null, 2),
)
