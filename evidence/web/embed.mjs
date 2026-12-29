// Single-sequence MiniLM inference. Only static, same-origin assets are fetched.
import { InferenceSession, Tensor, env } from './model/ort.wasm.min.mjs'

const folder = new URL('./model/', import.meta.url)
env.wasm.numThreads = 1
env.wasm.proxy = false
env.wasm.wasmPaths = folder.href

async function asset(name) {
  const r = await fetch(new URL(name, folder), { mode: 'same-origin', credentials: 'omit' })
  if (!r.ok) throw new Error('Encoder asset unavailable: ' + name)
  return r
}

async function load() {
  const parts = await Promise.all(
    [0, 1, 2, 3].map(
      async (i) => new Uint8Array(await (await asset('minilm-' + i + '.bin')).arrayBuffer()),
    ),
  )
  const bytes = new Uint8Array(22972370)
  let offset = 0
  for (const part of parts) {
    bytes.set(part, offset)
    offset += part.length
  }
  if (offset !== bytes.length) throw new Error('Incomplete encoder')
  const words = (await (await asset('vocab.txt')).text()).trimEnd().split(/\r?\n/)
  const vocab = new Map(words.map((word, index) => [word, index]))
  if (vocab.size !== 30522 || vocab.get('[CLS]') !== 101) throw new Error('Unexpected vocabulary')
  const session = await InferenceSession.create(bytes, {
    executionProviders: ['wasm'],
    executionMode: 'sequential',
  })
  return { vocab, session }
}

let ready
export function init() {
  ready ??= load().catch((e) => {
    ready = undefined
    throw e
  })
  return ready
}

// Split identifiers before tokenizing to retain words such as "confirm" in code.
export function input(row) {
  return [row.title, row.text]
    .filter(Boolean)
    .join('\n')
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/_/g, ' ')
}

// English uncased WordPiece with room for CLS and SEP in the 256-token window.
function encode(text, vocab) {
  const ids = [101]
  const clean = text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
  for (const [word] of clean.matchAll(/[\p{L}\p{N}]+|[\p{P}\p{S}]/gu)) {
    const start = ids.length
    for (let i = 0; i < word.length; ) {
      let j = word.length,
        token
      if (j <= 100) {
        for (; j > i; j--) {
          token = vocab.get((i ? '##' : '') + word.slice(i, j))
          if (token !== undefined) break
        }
      }
      if (token === undefined) {
        ids.length = start
        ids.push(100)
        break
      }
      ids.push(token)
      i = j
    }
    if (ids.length >= 255) break
  }
  return ids.slice(0, 255).concat(102)
}

export async function embed(text) {
  if (typeof text !== 'string' || !text.trim()) throw new Error('Expected nonempty text')
  const { vocab, session } = await init()
  const ids = encode(text, vocab)
  const tensor = (data) => new Tensor('int64', data, [1, ids.length])
  const { last_hidden_state: states } = await session.run({
    input_ids: tensor(BigInt64Array.from(ids, BigInt)),
    attention_mask: tensor(new BigInt64Array(ids.length).fill(1n)),
    token_type_ids: tensor(new BigInt64Array(ids.length)),
  })
  if (states.data.length !== ids.length * 384) throw new Error('Unexpected encoder output shape')
  // Every position is attended. Normalize the unpadded mean across all tokens.
  const vector = new Float32Array(384)
  for (let i = 0; i < states.data.length; i++) vector[i % 384] += states.data[i]
  const norm = Math.hypot(...vector)
  if (!Number.isFinite(norm) || norm === 0) throw new Error('Invalid encoder output')
  for (let i = 0; i < vector.length; i++) vector[i] /= norm
  return vector
}
