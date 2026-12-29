// Offline native runner for the same Qwen weights used by the browser.
// Install node-llama-cpp only in a disposable copy of evidence, as described in README.
import { createReadStream } from 'node:fs'
import { createHash } from 'node:crypto'
import { getLlama, LlamaLogLevel, LlamaChatSession } from 'node-llama-cpp'
export async function reader(modelPath) {
  const digest = createHash('sha256')
  for await (const chunk of createReadStream(modelPath)) digest.update(chunk)
  if (digest.digest('hex') !== '7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed')
    throw Error()
  const llama = await getLlama({ build: 'never', progressLogs: false, logLevel: LlamaLogLevel.disabled })
  const model = await llama.loadModel({ modelPath })
  const context = await model.createContext({ contextSize: 2048 })
  const seq = context.getSequence()
  return {
    async generate([system, user]) {
      await seq.clearHistory()
      const session = new LlamaChatSession({ contextSequence: seq, systemPrompt: system.content })
      try {
        return await session.prompt(user.content, {
          temperature: 0,
          topK: 1,
          seed: 0,
          maxTokens: 96,
          repeatPenalty: false,
        })
      } finally {
        session.dispose()
      }
    },
    async close() {
      await llama.dispose()
    },
  }
}
