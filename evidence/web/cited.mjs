import { selectLines, exactLine, messages, verifyDraft } from './answer.mjs'
import { recorded } from './recorded.mjs'

const reasons = {
  format: 'The response failed the single-answer format check.',
  overlap: 'Too little of the answer could be traced to this line.',
  negation: 'The wording changed a negative statement.',
  numbers: 'The response introduced a number missing from this line.',
  citation: 'The quoted text could not be located at the cited line.',
  abstained: 'The model found too little information to answer.',
}

export function answers({ $, el, button, link, address }) {
  let engine, current, controller
  const stop = () => {
    if (controller) {
      controller.abort()
      controller = null
      engine = null
    }
  }
  function unload() {
    stop()
    const old = engine
    engine = null
    old?.close().catch(() => {})
  }
  function reset(release = false) {
    current = null
    if (release) unload()
    else stop()
    $('answer').hidden = true
    for (const id of ['response', 'proof', 'writer', 'answerLabel', 'answerState'])
      $(id).replaceChildren()
  }

  function point(source) {
    if (current?.source !== source || !exactLine(source)) return
    const card = $('hits').children[source.rank]
    const toggle = card?.querySelector('.cap')
    if (!toggle) return
    if (toggle.getAttribute('aria-expanded') === 'false') toggle.click()
    const target = card.querySelectorAll('.row')[source.offset]
    if (!target) return
    target.classList.add('focus-line')
    target.tabIndex = -1
    target.focus({ preventScroll: true })
    target.scrollIntoView({ block: 'center', inline: 'nearest' })
  }
  function proof(source) {
    const { row, line, quote } = source
    const name = row.path?.split('/').pop() || row.file
    const page = /\.pdf$/i.test(name) ? ' · page ' + row.page : ''
    const lineLabel = name + page + ' · line ' + line
    const lineBox = el('div', null, 'proof-line')
    const see = button('[1] ' + lineLabel, () => point(source))
    see.title = 'Show this line in context'
    lineBox.append(see)
    if (row.path) lineBox.append(link('Open on GitHub', address({ ...row, start: line, end: line })))
    const block = el('blockquote', quote, /\.(py|ts|js|yml)$/i.test(name) ? 'code' : '')
    $('proof').replaceChildren(block, lineBox)
    const { choices } = current
    if (choices.length < 2) return
    const menu = el('details', null, 'other-lines')
    const summary = el('summary', 'Choose another line')
    const list = el('div', null, 'line-options')
    list.append(
      el(
        'small',
        'Selecting a line clears the last response. If Qwen is loaded, it will read the new line.',
      ),
    )
    for (const choice of choices) {
      const select = button('', () => {
        if (controller || current?.choices !== choices || !exactLine(choice)) return
        for (const line of $('hits').querySelectorAll('.focus-line')) line.classList.remove('focus-line')
        current.source = choice
        respond()
        $('proof').querySelector('.proof-line button')?.focus({ preventScroll: true })
        $('answer').scrollIntoView({ block: 'nearest' })
      })
      const file = choice.row.path?.split('/').pop() || choice.row.file
      const page = choice.row.page && /\.pdf$/i.test(file) ? ' · page ' + choice.row.page : ''
      select.disabled = source === choice
      select.append(
        el('strong', (choice === source ? 'Selected · ' : '') + file + page + ' · line ' + choice.line),
        el('span', choice.quote),
      )
      list.append(select)
    }
    menu.append(summary, list)
    $('proof').append(menu)
  }
  function display(outcome, caption) {
    const { source, query } = current
    const { claim, reason } = outcome || {}
    const text = $('response')
    text.classList.toggle('minor', !claim)
    $('answerLabel').textContent = claim
      ? query.endsWith('?')
        ? 'Answer'
        : 'Source summary'
      : reason
        ? 'Answer withheld'
        : 'Source excerpt'
    $('answerState').textContent = caption
    if (claim) {
      const marker = button('[1]', () => point(source), 'cite')
      marker.setAttribute('aria-label', 'Show cited line in context')
      text.replaceChildren(claim, ' ', marker)
    } else
      text.textContent = reason
        ? reasons[reason]
        : 'Check the selected line or generate a response on this device.'
    proof(source)
  }
  function previous() {
    const { query, source, privateMode } = current
    const { row, line, quote } = source
    const record = privateMode
      ? null
      : recorded.find(
          (r) =>
            r.query === query &&
            r.repo === row.repo &&
            r.rev === row.rev &&
            r.path === row.path &&
            r.line === line &&
            r.quote === quote,
        )
    if (record)
      display(record.reason ? record : verifyDraft(record.claim, source), 'Recorded · Qwen2.5 0.5B')
    else display(null, 'Exact text · no model used')
  }
  function options(error = '') {
    const picker = $('proof').querySelector('details')
    if (picker) picker.hidden = false
    const area = $('writer')
    area.replaceChildren()
    if (error) area.append(el('small', error))
    if (engine) {
      area.append(
        el('small', 'Check the meaning against the quote.'),
        button(
          'Unload model',
          () => {
            unload()
            previous()
            options()
          },
          'link',
        ),
      )
      return
    }
    const file = el('input')
    file.type = 'file'
    file.accept = '.gguf'
    file.id = 'weights'
    file.hidden = true
    file.onchange = () => {
      const chosen = file.files?.[0]
      file.value = ''
      if (chosen) load(chosen)
    }
    const generate = button(
      'Generate locally',
      () => {
        area.replaceChildren(
          el(
            'small',
            'Load Qwen2.5 0.5B (Q4_0) from Hugging Face or choose the same GGUF file. The download is fixed. Your question and documents stay in this tab.',
          ),
          button('Download 429 MB', () => load(), 'action'),
          button('Use local GGUF', () => file.click(), 'link'),
          button('Cancel', () => options(), 'link'),
          file,
        )
      },
      'link',
    )
    area.append(el('small', 'Check the meaning against the quote.'), generate)
  }
  function progress(label) {
    const picker = $('proof').querySelector('details')
    if (picker) {
      picker.open = false
      picker.hidden = true
    }
    const meter = el('progress')
    meter.setAttribute('aria-label', 'Model progress')
    const status = el('small', label)
    $('writer').replaceChildren(
      status,
      meter,
      button(
        'Stop',
        () => {
          unload()
          previous()
          options()
        },
        'link',
      ),
    )
    return (n) => {
      meter.value = n
      status.textContent =
        n < 0.9 ? 'Loading Qwen · ' + Math.round((n / 0.9) * 100) + '%' : 'Checking and starting Qwen…'
    }
  }
  async function load(file) {
    const job = (controller = new AbortController())
    const onProgress = progress('Loading local model…')
    try {
      const { initLLM } = await import('./llm.mjs')
      if (job.signal.aborted) return
      const loaded = await initLLM({ file, onProgress, signal: job.signal })
      if (job.signal.aborted) {
        await loaded.close()
        return
      }
      controller = null
      engine = loaded
      await generate()
    } catch {
      if (job.signal.aborted) return
      controller = null
      options(
        file
          ? 'Check the Q4_0 file and available memory.'
          : 'Download or startup failed. Try a local Q4_0 file in a recent browser.',
      )
    }
  }
  async function generate() {
    const job = (controller = new AbortController())
    const { query, source } = current
    const t = performance.now()
    progress('Writing an answer on this device…')
    try {
      const result = await engine.generate(messages(query, source), job.signal)
      if (job.signal.aborted) return
      const sec = ((performance.now() - t) / 1000).toFixed(1)
      controller = null
      display(verifyDraft(result, source), 'Live · Qwen2.5 0.5B · ' + sec + ' s')
      options()
    } catch {
      if (job.signal.aborted) return
      controller = null
      unload()
      options('Local generation failed. Reload the model to try again.')
    }
  }
  function render(query, hits, privateMode) {
    const choices = selectLines(query, hits)
    const source = choices[0]
    if (!exactLine(source)) {
      $('answer').hidden = false
      $('answerLabel').textContent = 'Answer withheld'
      $('response').classList.add('minor')
      $('response').textContent = 'No matching line to cite. Try a more specific question.'
      if (engine)
        $('writer').append(
          button(
            'Unload model',
            () => {
              unload()
              $('writer').replaceChildren()
            },
            'link',
          ),
        )
      return
    }
    current = { source, query, privateMode, choices }
    respond()
  }
  function respond() {
    $('answer').hidden = false
    if (engine) {
      display(null, 'Selected source')
      generate()
    } else {
      previous()
      options()
    }
  }
  return { reset, render }
}
