// Local copy of the pinned, standalone browser build. No CDN imports.
import { copyFile, mkdir } from 'node:fs/promises'

const runtime = new URL('../web/runtime/', import.meta.url)
const library = new URL('../node_modules/@wllama/wllama/', import.meta.url)
await mkdir(runtime, { recursive: true })
for (const [source, target] of [
  ['esm/index.js', 'wllama.mjs'],
  ['esm/wasm/wllama.wasm', 'wllama.wasm'],
  ['LICENCE', 'wllama-LICENSE.txt'],
]) {
  await copyFile(new URL(source, library), new URL(target, runtime))
}
