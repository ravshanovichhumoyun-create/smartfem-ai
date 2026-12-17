import { useCallback, useEffect, useRef, useState } from 'react'
import { mediaErrorKey, toWav } from './media'

export const MAX_SECONDS = 120
const BARS = 18

/** Mikrofondan ovoz yozish: taymer, to'lqin balandliklari va WAV fayl qaytaradi. */
export function useRecorder() {
  const [rec, setRec] = useState({ on: false, seconds: 0, levels: Array(BARS).fill(0.15), error: '' })
  const r = useRef({})

  const cleanup = useCallback(() => {
    const x = r.current
    clearInterval(x.timer)
    x.stream?.getTracks().forEach((t) => t.stop())
    x.ctx?.close().catch(() => {})
    r.current = {}
    setRec((s) => ({ ...s, on: false, seconds: 0, levels: Array(BARS).fill(0.15) }))
  }, [])

  useEffect(() => () => { if (r.current.recorder) r.current.recorder.onstop = null; cleanup() }, [cleanup])

  /** Yozishni boshlaydi. Ruxsat berilmasa error kalitini (assistant.err.*) qaytaradi, aks holda null. */
  const start = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const ctx = new (window.AudioContext || window.webkitAudioContext)()
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 64
      ctx.createMediaStreamSource(stream).connect(analyser)
      const recorder = new MediaRecorder(stream)
      const chunks = []
      recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data)
      recorder.start()
      const bins = new Uint8Array(analyser.frequencyBinCount)
      let seconds = 0
      const timer = setInterval(() => {
        analyser.getByteFrequencyData(bins)
        const levels = Array.from({ length: BARS }, (_, i) => Math.max(0.15, (bins[i % bins.length] || 0) / 255))
        seconds += 0.1
        setRec({ on: true, seconds: Math.floor(seconds), levels, error: '' })
      }, 100)
      r.current = { stream, ctx, recorder, chunks, timer }
      setRec({ on: true, seconds: 0, levels: Array(BARS).fill(0.15), error: '' })
      return null
    } catch (e) {
      cleanup()
      return mediaErrorKey(e, 'mic')
    }
  }, [cleanup])

  /** Yozishni tugatadi va WAV faylni qaytaradi (juda qisqa bo'lsa null). */
  const stop = useCallback(() => new Promise((resolve) => {
    const { recorder, chunks } = r.current
    if (!recorder) return resolve(null)
    recorder.onstop = async () => {
      cleanup()
      const blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' })
      if (blob.size < 1000) return resolve(null)
      try { resolve(await toWav(blob)) } catch { resolve(new File([blob], 'voice', { type: blob.type })) }
    }
    recorder.stop()
  }), [cleanup])

  const cancel = useCallback(() => {
    const { recorder } = r.current
    if (recorder) recorder.onstop = null
    if (recorder?.state === 'recording') recorder.stop()
    cleanup()
  }, [cleanup])

  return { rec, start, stop, cancel }
}
