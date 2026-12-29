// Isolated static request. This worker receives no document, query, prompt or control message.
const modelURL =
  'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_0.gguf'
const modelSize = 428730208
const wrongFile = 'Wrong size'
async function download(signal) {
  const response = await fetch(modelURL, {
    signal,
    credentials: 'omit',
    referrerPolicy: 'no-referrer',
    cache: 'no-store',
  })
  if (!response.ok || !response.body) throw new Error('Model download unavailable.')
  const length = response.headers.get('content-length')
  if (length && Number(length) !== modelSize) {
    await response.body.cancel()
    throw new Error(wrongFile)
  }
  return response.body
}

async function transfer() {
  const stream = await download()
  const data = new Uint8Array(modelSize)
  const reader = stream.getReader()
  let size = 0
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    if (size + value.length > modelSize) throw Error()
    data.set(value, size)
    size += value.length
    self.postMessage({ size })
  }
  if (size !== modelSize) throw Error()
  self.postMessage({ bytes: data.buffer }, [data.buffer])
}
transfer().catch(() => self.postMessage({ error: true }))
