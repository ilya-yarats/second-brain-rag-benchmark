import { checkNotes } from './notes.mjs'
self.onmessage = (e) => self.postMessage(checkNotes(e.data))
