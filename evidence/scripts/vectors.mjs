// Use ONNX Runtime's exact browser WASM bundle for corpus and query embeddings.
// node --experimental-vm-modules scripts/vectors.mjs
import vm from 'node:vm'
import { readFile, writeFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

const web = new URL('../web/', import.meta.url)
const base = new URL('https://localhost.invalid/')
async function local(url) {
  const address = new URL(url)
  if (address.origin !== base.origin || !/^\/(embed\.mjs|model\/[\w.-]+)$/.test(address.pathname))
    throw new Error('Only encoder files are available')
  return readFile(new URL(address.pathname.slice(1), web))
}

export async function encoder() {
  if (!vm.SourceTextModule) throw new Error('Run Node with --experimental-vm-modules')
  const context = vm.createContext({
    WebAssembly,
    URL,
    Response,
    Request,
    TextEncoder,
    TextDecoder,
    console,
    setTimeout,
    clearTimeout,
    performance,
    location: base,
    navigator: { hardwareConcurrency: 1 },
    fetch: async (url) =>
      new Response(await local(url), {
        headers: {
          'Content-Type': String(url).endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream',
        },
      }),
  })
  vm.runInContext('globalThis.window = globalThis; globalThis.self = globalThis', context)
  const modules = new Map()
  async function link(specifier, from) {
    const identifier = new URL(specifier, from?.identifier || base).href
    if (!modules.has(identifier)) {
      const mod = new vm.SourceTextModule((await local(identifier)).toString(), {
        identifier,
        context,
        initializeImportMeta(meta) {
          meta.url = identifier
        },
        importModuleDynamically: async (spec, ref) => {
          const dep = await link(spec, ref)
          if (dep.status === 'unlinked') await dep.link(link)
          if (dep.status === 'linked') await dep.evaluate()
          return dep
        },
      })
      modules.set(identifier, mod)
    }
    return modules.get(identifier)
  }
  const mod = await link('embed.mjs')
  await mod.link(link)
  await mod.evaluate()
  return mod.namespace
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  const sources = JSON.parse(await readFile(new URL('sources.json', web), 'utf8'))
  const { input, embed } = await encoder()
  const buffer = Buffer.alloc(sources.length * 384 * 4)
  let cursor = 0
  for (const source of sources) {
    const vector = await embed(input(source))
    if (Math.abs(Math.hypot(...vector) - 1) > 1e-5) throw new Error('Non-unit vector')
    for (const value of vector) cursor = buffer.writeFloatLE(value, cursor)
  }
  if (!sources.length || cursor !== buffer.length) throw new Error('Unexpected vector count')
  await writeFile(new URL('vectors.bin', web), buffer)
  console.log('Encoded', sources.length, 'rows in', buffer.length, 'bytes.')
}
