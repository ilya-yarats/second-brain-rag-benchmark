// Only the text reader, worker and DOCX decompressor are needed in production.
import { copyFile, mkdir } from 'node:fs/promises'

const vendor = new URL('../web/vendor/', import.meta.url)
await mkdir(vendor, { recursive: true })
const assets = {
  'pdfjs-dist/legacy/build/pdf.min.mjs': 'pdf.min.mjs',
  'pdfjs-dist/legacy/build/pdf.worker.min.mjs': 'pdf.worker.min.mjs',
  'pdfjs-dist/LICENSE': 'pdfjs-LICENSE.txt',
  'fflate/esm/browser.js': 'fflate.mjs',
  'fflate/LICENSE': 'fflate-LICENSE.txt',
}
for (const [source, name] of Object.entries(assets)) {
  await copyFile(new URL('../node_modules/' + source, import.meta.url), new URL(name, vendor))
}
