// No URL, form data, browser storage or HTML rendering. Only local File bytes.
const MAX_BYTES = 8 * 1024 * 1024
const MAX_PAGES = 40
const MAX_CHARS = 200_000
const TEXT = new Set(['txt', 'md', 'py', 'js', 'ts'])
const utf8 = new TextDecoder('utf-8', { fatal: true })

function checkLength(length) {
  if (length > MAX_CHARS)
    throw new RangeError('Please choose a shorter file with up to 200,000 characters.')
}

async function pdfPages(file) {
  const pdf = await import('./vendor/pdf.min.mjs')
  pdf.GlobalWorkerOptions.workerSrc = new URL('./vendor/pdf.worker.min.mjs', import.meta.url).href
  const task = pdf.getDocument({
    data: new Uint8Array(await file.arrayBuffer()),
    isEvalSupported: false,
    disableFontFace: true,
    useSystemFonts: false,
    enableXfa: false,
    useWorkerFetch: false,
    useWasm: false,
    disableAutoFetch: true,
    disableStream: true,
    disableRange: true,
    verbosity: 0,
  })
  const pages = []
  let length = 0
  try {
    const document = await task.promise
    if (document.numPages > MAX_PAGES) throw new RangeError('Choose a PDF of up to 40 pages.')
    for (let n = 1; n <= document.numPages; n++) {
      const page = await document.getPage(n)
      const { items } = await page.getTextContent()
      let text = ''
      for (const item of items) {
        if (typeof item.str !== 'string') continue
        text += item.str
        if (item.hasEOL) text += '\n'
        checkLength(length + text.length)
      }
      // Keep blank pages so citation numbers remain aligned with the original.
      pages.push(text.trim())
      length += text.length
      page.cleanup()
    }
  } catch (error) {
    if (error instanceof RangeError) throw error
    if (error.name === 'PasswordException') throw new Error('Choose an unlocked PDF.')
    throw new Error('This PDF could not be read. Try saving a text copy.')
  } finally {
    await task.destroy()
  }
  if (!pages.some(Boolean))
    throw new Error('No selectable text found. Run OCR on the scan or paste its text.')
  return pages
}

async function docxText(file) {
  const { unzipSync } = await import('./vendor/fflate.mjs')
  const part = 'word/document.xml'
  let found = false
  let xml
  try {
    const files = unzipSync(new Uint8Array(await file.arrayBuffer()), {
      filter({ name, originalSize }) {
        if (name !== part) return false
        if (found || originalSize > MAX_BYTES) throw new Error()
        found = true
        return true
      },
    })
    if (!found || !files[part] || files[part].length > MAX_BYTES) throw new Error()
    xml = utf8.decode(files[part])
    if (/<!DOCTYPE|<!ENTITY/i.test(xml)) throw new Error()
  } catch {
    throw new Error('Cannot read this DOCX. Choose a smaller unlocked file or paste its text.')
  }
  // Only the main document body. Ignore relationships, macros, pictures and metadata.
  const dom = new DOMParser().parseFromString(xml, 'application/xml')
  const root = dom.documentElement
  const namespaces = [
    'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'http://purl.oclc.org/ooxml/wordprocessingml/main',
  ]
  if (root.localName !== 'document' || !namespaces.includes(root.namespaceURI)) {
    throw new Error('The Word document is unreadable. Try a PDF or text copy.')
  }
  let text = ''
  for (const node of root.getElementsByTagNameNS(root.namespaceURI, '*')) {
    if (node.localName === 'p' || node.localName === 'br' || node.localName === 'cr') text += '\n'
    else if (node.localName === 'tab') text += '\t'
    else if (node.localName === 't') text += node.textContent
    checkLength(text.length)
  }
  // DOCX pagination depends on the Word renderer. Treat it as one text document.
  return text.trim()
}

// Promise<string[]> with one entry per physical PDF page or a single plain document.
export async function readDocument(file) {
  const ext = file?.name?.split('.').pop().toLowerCase()
  if (!file?.size) throw new Error('Choose a nonempty file.')
  if (file.size > MAX_BYTES) throw new Error('Choose a file of up to 8 MB.')
  if (ext === 'pdf') return pdfPages(file)
  let text
  if (ext === 'docx') {
    text = await docxText(file)
  } else if (TEXT.has(ext)) {
    try {
      text = utf8.decode(await file.arrayBuffer()).replace(/\r\n?/g, '\n')
      if (text.includes('\0')) throw new Error()
    } catch {
      throw new Error('Choose a UTF-8 text file.')
    }
    checkLength(text.length)
  } else {
    throw new Error('Choose a PDF, DOCX, TXT, MD, JS, TS or PY file.')
  }
  if (!text.trim()) throw new Error('No readable text found. Paste your text or choose another file.')
  return [text]
}
