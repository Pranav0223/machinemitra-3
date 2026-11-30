import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../services/api'
import { LANGS } from '../i18n/strings'

const speechCode = (lang) => LANGS.find((l) => l.code === lang)?.speech || 'en-IN'
const Rec = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)

/**
 * Speech input. Browser Web Speech API by default (no key; Chrome/Edge).
 * If the server has Sarvam configured, records audio and sends it to
 * /api/voice/transcribe. `error` is an i18n key so the message is shown in the
 * reader's language. `source` tells the incident record how the text was made.
 */
export function useSpeechInput(lang, serverStt) {
  const [listening, setListening] = useState(false)
  const [interim, setInterim] = useState('')
  const [error, setError] = useState(null)
  const recRef = useRef(null)
  const mediaRef = useRef(null)
  const timerRef = useRef(null)
  const supported = Boolean(serverStt ? navigator.mediaDevices : Rec)

  const stop = useCallback(() => {
    clearTimeout(timerRef.current)
    recRef.current?.stop()
    if (mediaRef.current?.state === 'recording') mediaRef.current.stop()
  }, [])

  const start = useCallback((onFinal, { timeoutMs = 0, onSilence } = {}) => {
    setError(null); setInterim('')
    clearTimeout(timerRef.current)
    if (timeoutMs) timerRef.current = setTimeout(() => { onSilence?.(); stop() }, timeoutMs)
    if (serverStt && navigator.mediaDevices) {
      navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
        const mr = new MediaRecorder(stream); const chunks = []
        mr.ondataavailable = (e) => chunks.push(e.data)
        mr.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop()); setListening(false)
          const fd = new FormData()
          fd.append('file', new Blob(chunks, { type: 'audio/webm' }), 'report.webm')
          fd.append('language', lang)
          try {
            const r = await api.form('/voice/transcribe', fd)
            if (r.available && r.transcript) onFinal(r.transcript, 'sarvam')
            else setError('errSpeechServer')
          } catch { setError('errSpeechServer') }
        }
        mediaRef.current = mr; mr.start(); setListening(true)
      }).catch(() => { setError('errMicDenied'); clearTimeout(timerRef.current) })
      return
    }
    if (!Rec) { setError('errVoiceUnsupported'); return }
    const rec = new Rec()
    rec.lang = speechCode(lang); rec.interimResults = true; rec.continuous = false
    let finalText = ''
    rec.onresult = (e) => {
      let txt = ''
      for (let i = 0; i < e.results.length; i++) {
        txt += e.results[i][0].transcript
        if (e.results[i].isFinal) finalText = txt
      }
      setInterim(txt)
    }
    rec.onerror = (e) => {
      setError(e.error === 'not-allowed' || e.error === 'service-not-allowed' ? 'errMicDenied'
        : e.error === 'no-speech' ? 'errNoSpeech' : e.error === 'aborted' ? null : 'errSpeechGeneric')
      setListening(false)
    }
    rec.onend = () => {
      clearTimeout(timerRef.current); setListening(false)
      const out = (finalText || '').trim()
      if (out) onFinal(out, 'browser')
    }
    recRef.current = rec
    try { rec.start(); setListening(true) } catch { setError('errSpeechGeneric') }
  }, [lang, serverStt, stop])

  useEffect(() => () => { clearTimeout(timerRef.current); recRef.current?.abort?.() }, [])
  return { listening, interim, error, supported, start, stop, clearError: () => setError(null) }
}

/**
 * Speech output. Resolves when speaking has FINISHED, so the caller can open
 * the microphone right after (hands-free). Sarvam TTS when configured, else the
 * browser voice for the language, else nothing (the text stays on screen).
 */
export function speak(text, lang, serverTts) {
  return new Promise((resolve) => {
    if (!text) return resolve('none')
    const viaBrowser = () => {
      if (!window.speechSynthesis) return resolve('none')
      const code = speechCode(lang)
      const voices = window.speechSynthesis.getVoices()
      const voice = voices.find((v) => v.lang === code) || voices.find((v) => v.lang?.startsWith(code.slice(0, 2)))
      if (!voice && lang !== 'en') return resolve('none')   // no voice for this language on this device
      const u = new SpeechSynthesisUtterance(text)
      u.lang = code; if (voice) u.voice = voice; u.rate = 0.95
      // Some browsers never fire onend: cap the wait by text length.
      const guard = setTimeout(() => resolve('browser'), Math.max(2500, text.length * 110))
      u.onend = () => { clearTimeout(guard); resolve('browser') }
      u.onerror = () => { clearTimeout(guard); resolve('none') }
      window.speechSynthesis.cancel(); window.speechSynthesis.speak(u)
    }
    if (!serverTts) return viaBrowser()
    api.post('/voice/tts', { text, language: lang }).then((r) => {
      if (!r.available) return viaBrowser()
      const a = new Audio(`data:audio/wav;base64,${r.audio_base64}`)
      a.onended = () => resolve('sarvam'); a.onerror = () => resolve('none')
      a.play().catch(() => viaBrowser())
    }).catch(viaBrowser)
  })
}

export function stopSpeaking() {
  try { window.speechSynthesis?.cancel() } catch { /* ignore */ }
}
