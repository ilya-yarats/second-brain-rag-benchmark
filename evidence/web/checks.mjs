// Small, manually reviewed regression anchors. No query-specific logic in ranking.
import { examples } from './examples.mjs'
import { index } from './search.mjs'
export const anchors = [
  [
    'contacts_mcp.py',
    73,
    'The write schema requires confirmation. It does not establish least privilege.',
  ],
  [
    'contacts_mcp.py',
    267,
    'The server handles protocol initialization. Retrieval needs separate evidence.',
  ],
  [
    '.github/workflows/ci.yml',
    22,
    'The workflow runs tests. This does not establish Kubernetes or Terraform use.',
  ],
  [
    '.github/workflows/ci.yml',
    23,
    'Python commands run in CI. A language mention is insufficient to establish a backend stack.',
  ],
  [null, 0, 'No matching TypeScript implementation in this selection.'],
  [null, 0, 'No evidence of handling protected health information in this selection.'],
]
export function checkPublic(rows) {
  const run = index(rows)
  return examples.map(([, q], i) => {
    const [path, line, why] = anchors[i]
    const result = run(q).results.slice(0, 3)
    const found = path
      ? result.some(({ row: r }) => r.path.endsWith(path) && r.start <= line && line <= r.end)
      : !result.length
    return { q, found, why }
  })
}
