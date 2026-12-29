// Only called after the user explicitly chooses to load the local writer.
const modelSize = 428730208
const modelSHA256 = '7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed'
const wrongFile = 'Expected the official Qwen2.5-0.5B-Instruct Q4_0 GGUF (428,730,208 bytes).'

function check(signal) {
  if (signal?.aborted) throw new DOMException('Stopped', 'AbortError')
}

function download(signal, onProgress) {
  return new Promise((resolve, reject) => {
    const job = new Worker(new URL('./download.mjs', import.meta.url), { type: 'module' })
    const end = () => {
      job.terminate()
      signal?.removeEventListener('abort', fail)
    }
    function fail() {
      end()
      reject(new Error('Model unavailable.'))
    }
    job.onerror = fail
    job.onmessage = ({ data }) => {
      if (data.error) return fail()
      if (data.bytes) {
        end()
        resolve(new Uint8Array(data.bytes))
      } else onProgress((0.9 * data.size) / modelSize)
    }
    signal?.addEventListener('abort', fail, { once: true })
    if (signal?.aborted) fail()
  })
}

// Apply exactly the same byte limit and digest check to both input paths.
// Only a verified Blob reaches the GGUF reader. Avoid the library's URL cache.
async function weights(file, onProgress, signal) {
  if (file != null && (!(file instanceof Blob) || file.size !== modelSize)) {
    throw new Error(wrongFile)
  }
  const data = file ? new Uint8Array(await file.arrayBuffer()) : await download(signal, onProgress)
  check(signal)
  if (data.byteLength !== modelSize) throw new Error(wrongFile)
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', data))
  check(signal)
  if (Array.from(hash, (n) => n.toString(16).padStart(2, '0')).join('') !== modelSHA256) {
    throw new Error('Model SHA-256 mismatch. The file was rejected.')
  }
  onProgress(0.95)
  check(signal)
  return new Blob([data])
}

const quiet = { debug() {}, log() {}, warn() {}, error() {} }

export async function initLLM({ file, onProgress = () => {}, signal } = {}) {
  check(signal)
  if (!globalThis.crypto?.subtle) throw new Error('Model verification requires HTTPS or localhost.')
  // Probe the same i8x16.relaxed_swizzle instruction as wllama before
  // requesting the large model. The alternate CDN runtime is disabled.
  const simd = new Uint8Array([
    0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 15, 1, 13, 0, 65, 0, 253, 15,
    65, 0, 253, 15, 253, 128, 2, 11,
  ])
  if (!globalThis.WebAssembly?.validate(simd)) {
    throw new Error('This browser lacks WebAssembly relaxed SIMD support.')
  }
  const { Wllama } = await import('./runtime/wllama.mjs')
  const engine = new Wllama(
    { default: new URL('./runtime/wllama.wasm', import.meta.url).href },
    { logger: quiet, suppressNativeLog: true },
  )
  engine.setCompat(null) // Never fall back to a remote WASM build.
  let closing
  const close = () => (closing ??= engine.exit())

  check(signal)
  const blob = await weights(file, onProgress, signal)
  check(signal)
  signal?.addEventListener('abort', close, { once: true })
  try {
    await engine.loadModel([blob], {
      n_threads: 1,
      n_gpu_layers: 0,
      rpc_workers: 0,
      n_parallel: 1,
      n_ctx: 2048,
      n_batch: 128,
      n_ubatch: 128,
      ctx_shift: false,
      cache_idle_slots: false,
      n_ctx_checkpoints: 0,
      jinja: true,
    })
    check(signal)
    onProgress(1)
    check(signal)
  } catch {
    await engine.exit()
    check(signal)
    throw new Error('Could not start the local model. Check browser WASM support and free memory.')
  } finally {
    signal?.removeEventListener('abort', close)
  }

  let busy = false
  async function generate(messages, signal) {
    check(signal)
    if (closing) throw new Error('Reload the model before generating another answer.')
    if (busy) throw new Error('The local model is already generating.')
    busy = true
    // Terminate the worker even during prompt processing. An abort unloads it.
    signal?.addEventListener('abort', close, { once: true })
    try {
      // The verified model supplies the Qwen ChatML template. Never pass
      // tools, media, URLs or arbitrary generation options from the caller.
      const result = await engine.createChatCompletion({
        messages: messages.map(({ role, content }) => {
          if (!['system', 'user', 'assistant'].includes(role) || typeof content !== 'string') {
            throw new TypeError('Expected text messages.')
          }
          return { role, content }
        }),
        cache_prompt: false,
        temperature: 0,
        top_k: 1,
        seed: 0,
        max_tokens: 96,
      })
      check(signal)
      const text = result.choices[0].message.content?.trim()
      if (!text) throw new Error('Empty completion.')
      return text
    } catch {
      check(signal)
      // Never expose native errors, which may contain prompt data.
      throw new Error('Local generation failed. Try a shorter question or less context.')
    } finally {
      signal?.removeEventListener('abort', close)
      busy = false
    }
  }
  return { generate, close }
}
