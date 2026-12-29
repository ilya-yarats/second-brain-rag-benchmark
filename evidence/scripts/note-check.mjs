// Offline known-item retrieval. Never print or write paths, queries, texts or IDs.
import { readNotes } from './read-notes.mjs'
import { checkNotes } from '../web/notes.mjs'
async function main(roots) {
  const records = await readNotes(roots)
  const report = checkNotes(records)
  console.log(JSON.stringify(report))
}
main(process.argv.slice(2)).catch(() => {
  console.error('Provide readable local Markdown folders. No file details were logged.')
  process.exitCode = 1
})
