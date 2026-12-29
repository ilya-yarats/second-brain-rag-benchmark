// Citations identify a particular line in this search, never a model-provided URL.
import { words } from './search.mjs'

const unique = (xs) => [...new Set(xs)]
const clean = (s) =>
  s
    .replace(/<\|/g, '‹|')
    .replace(/\[(\d+)\]/g, '($1)')
    .replace(/[\u0000-\u001f]/g, ' ')
const overlaps = (a, b) => a.filter((x) => b.includes(x))
const terms = (s) => unique(words(s.replace(/([a-z])([A-Z])/g, '$1 $2')))
const negatives =
  /(?:^|[^\p{L}])(?:never|no|not|without|cannot|doesn’t|doesn't|не|нет|нельзя|без)(?!\p{L})/iu
const digits = (s) => s.match(/[+-]?\d+(?:[.,:]\d+)*(?:%)?/g) || []

// Build the only evidence the reader can cite. File names and titles alone never qualify.
export function selectLines(question, hits) {
  const query = terms(question.slice(0, 440))
  const choices = [],
    seen = new Set()
  for (const [rank, hit] of hits.slice(0, 5).entries()) {
    const { row, via = [] } = hit
    const match = unique([...query, ...via.map((pair) => pair[1])])
    const list = []
    for (const [offset, raw] of row.text.split('\n').entries()) {
      const line = raw.trim()
      if (line.length < 8 || line.endsWith('?') || line.length > 1800) continue
      const parts = line.length <= 296 ? [line] : line.match(/.{1,294}(?:\s+|$)|.{1,294}/gu) || []
      for (const part of parts) {
        const quote = part.trim(),
          tokens = terms(quote)
        if (tokens.length < 2 || seen.has(quote)) continue
        const matches = overlaps(match, tokens)
        if (!matches.length || (query.length >= 4 && matches.length === 1 && matches[0].length < 3))
          continue
        const weight =
          matches.length +
          Math.min(0.45, tokens.length / 24) +
          (/\b(?:must|requires?|return|explicit|run|uses?|before)\b/i.test(quote) ? 0.25 : 0) +
          (/^"[^"]+": \("\w/.test(quote) ? 1.7 : 0) +
          (/^- run: [\w.-]+ -m [\w.-]+$/.test(quote) ? 0.7 : 0) -
          (quote.startsWith('#') ? 0.55 : 0) -
          rank * 0.4
        list.push({ row, rank, offset, quote, weight, line: row.start + offset })
      }
    }
    list.sort((a, b) => b.weight - a.weight || a.offset - b.offset)
    for (const item of list.slice(0, 2)) {
      if (!seen.has(item.quote)) {
        choices.push(item)
        seen.add(item.quote)
      }
    }
  }
  return choices.sort((a, b) => b.weight - a.weight || a.rank - b.rank).slice(0, 6)
}

// Supply a single, preselected span. The model cannot pick a different citation after writing.
export function messages(question, source) {
  if (!exactLine(source)) throw Error('Invalid evidence span')
  const ask = question.trim().endsWith('?')
    ? 'Question: ' + clean(question.slice(0, 440))
    : 'Summarize the action or requirement in this excerpt in one short sentence.'
  return [
    {
      role: 'system',
      content:
        'Give a short answer using the exact words from the text. Do not add facts. If there is no evidence, reply UNKNOWN.',
    },
    { role: 'user', content: 'Text: ' + clean(source.quote) + '\n' + ask + '\nAnswer:' },
  ]
}

export function exactLine(c) {
  return (
    !!c &&
    Number.isInteger(c.offset) &&
    c.offset >= 0 &&
    c.line === c.row.start + c.offset &&
    c.line <= c.row.end &&
    !!c.quote &&
    !!c.row.text.split('\n')[c.offset]?.includes(c.quote)
  )
}

// Passing these checks does not prove that the source entails the answer.
export function verifyDraft(raw, source) {
  if (!exactLine(source)) return { reason: 'citation' }
  const claim = raw.trim(),
    q = source.quote
  if (!claim || /^unknown\b/i.test(claim)) return { reason: 'abstained' }
  if (
    claim.length > 360 ||
    /[\n\r]|\[\d+\]|https?:|<\||\S+@\S+|[?？]|\bUNKNOWN\b|[.!]\s+\p{Lu}/iu.test(claim)
  )
    return { reason: 'format' }
  if (digits(claim).some((d) => !digits(q).includes(d))) return { reason: 'numbers' }
  if (negatives.test(claim) !== negatives.test(q)) return { reason: 'negation' }
  const tokens = terms(claim),
    shared = overlaps(tokens, terms(q))
  if (shared.length < 2 || shared.length / tokens.length < 0.7) return { reason: 'overlap' }
  return { claim, source }
}
