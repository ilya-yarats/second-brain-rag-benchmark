import { readdir, readFile, lstat } from 'node:fs/promises'
import { join } from 'node:path'
async function* files(dir) {
  if (!(await lstat(dir)).isDirectory()) throw Error()
  for (const f of (await readdir(dir, { withFileTypes: true })).sort((a, b) =>
    a.name.localeCompare(b.name),
  )) {
    if (
      f.name.startsWith('.') ||
      f.isSymbolicLink() ||
      /^(?:node_modules|templates?|cache|vendor|trash|_system|_?private|assets)$/i.test(f.name)
    )
      continue
    const path = join(dir, f.name)
    if (f.isDirectory()) yield* files(path)
    else if (f.isFile() && /\.md$/i.test(f.name) && (await lstat(path)).size <= 500000) yield path
  }
}
export async function readNotes(roots) {
  if (!roots.length) throw Error()
  const records = []
  for (const root of roots)
    for await (const file of files(root)) {
      records.push(await readFile(file, 'utf8'))
    }
  return records
}
