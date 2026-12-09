type PackOptions = { langs: string[]; processLocally: boolean }

export type BrowserRecognition = {
  lang: string
  interimResults: boolean
  processLocally?: boolean
  start: () => void
  stop: () => void
  abort?: () => void
  onresult?: (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void
  onerror?: () => void
  onend?: () => void
}

type RecognitionClass = {
  new (): BrowserRecognition
  available?: (options: PackOptions) => Promise<string>
  install?: (options: PackOptions) => Promise<boolean>
}

const languages = ['en-IN', 'en-US', 'en-GB']

export async function onDeviceRecognition(installing: () => void) {
  const speechWindow = window as Window & { SpeechRecognition?: RecognitionClass; webkitSpeechRecognition?: RecognitionClass }
  const Recognition = speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition
  if (!Recognition?.available) return
  const recognizer = new Recognition()
  if (!('processLocally' in recognizer)) return
  const states = await Promise.all(languages.map(lang => Recognition.available!({ langs: [lang], processLocally: true })
    .catch(() => 'unavailable')))
  let index = states.indexOf('available')
  if (index < 0 && Recognition.install) {
    const until = performance.now() + 9000
    for (const [candidate, state] of states.entries()) {
      if (state !== 'downloadable' && state !== 'downloading') continue
      const remaining = until - performance.now()
      if (remaining <= 0) break
      installing()
      let timer: number | undefined
      try {
        const installed = await Promise.race([
          Recognition.install({ langs: [languages[candidate]], processLocally: true }).catch(() => false),
          new Promise<boolean>(resolve => { timer = window.setTimeout(() => resolve(false), remaining) }),
        ])
        if (installed) { index = candidate; break }
      } finally { window.clearTimeout(timer) }
    }
  }
  if (index < 0) return
  recognizer.processLocally = true
  recognizer.lang = languages[index]
  recognizer.interimResults = false
  return recognizer
}

export function browserVoice() {
  const voices = window.speechSynthesis?.getVoices().filter(voice => voice.localService) ?? []
  return languages.map(lang => voices.find(voice => voice.lang === lang)).find(Boolean)
    ?? voices.find(voice => voice.lang.toLowerCase().startsWith('en'))
}

export async function recordingWav(clip: Blob) {
  const sampleRate = 16000
  const decoder = new OfflineAudioContext(1, 1, sampleRate)
  const recording = await decoder.decodeAudioData(await clip.arrayBuffer())
  const frames = Math.min(Math.ceil(recording.duration * sampleRate), sampleRate * 20)
  const renderer = new OfflineAudioContext(1, frames, sampleRate)
  const input = renderer.createBufferSource()
  input.buffer = recording
  input.connect(renderer.destination)
  input.start()
  const audio = (await renderer.startRendering()).getChannelData(0)
  const data = new DataView(new ArrayBuffer(44 + audio.length * 2))
  function marker(offset: number, value: string) {
    for (let i = 0; i < value.length; i++) data.setUint8(offset + i, value.charCodeAt(i))
  }
  marker(0, 'RIFF'); data.setUint32(4, data.byteLength - 8, true); marker(8, 'WAVE')
  marker(12, 'fmt '); data.setUint32(16, 16, true); data.setUint16(20, 1, true); data.setUint16(22, 1, true)
  data.setUint32(24, sampleRate, true); data.setUint32(28, sampleRate * 2, true)
  data.setUint16(32, 2, true); data.setUint16(34, 16, true)
  marker(36, 'data'); data.setUint32(40, audio.length * 2, true)
  audio.forEach((value, index) => data.setInt16(44 + index * 2, Math.max(-1, Math.min(1, value)) * 32767, true))
  return new Blob([data], { type: 'audio/wav' })
}
