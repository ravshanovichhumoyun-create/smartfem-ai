// Brauzerda rasm siqish va ovozni WAV ga o'tkazish (Gemini WAV ni ishonchli qabul qiladi).
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024

/** Rasm 5 MB dan katta bo'lsa, kichraytirib JPEG qiladi. Kichik rasmga tegmaydi. HEIC kabi o'qib bo'lmasa — o'zini qaytaradi. */
export async function compressImage(file, maxBytes = MAX_IMAGE_BYTES) {
  if (file.size <= maxBytes) return file
  try {
    const bitmap = await createImageBitmap(file)
    let side = 2000
    for (let attempt = 0; attempt < 6; attempt++) {
      const scale = Math.min(1, side / Math.max(bitmap.width, bitmap.height))
      const canvas = document.createElement('canvas')
      canvas.width = Math.round(bitmap.width * scale)
      canvas.height = Math.round(bitmap.height * scale)
      canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height)
      const blob = await new Promise((r) => canvas.toBlob(r, 'image/jpeg', 0.85 - attempt * 0.08))
      if (blob && blob.size <= maxBytes) return new File([blob], 'photo.jpg', { type: 'image/jpeg' })
      side = Math.round(side * 0.75)
    }
  } catch { /* o'qib bo'lmadi: asl faylni yuboramiz, server 10 MB gacha qabul qiladi */ }
  return file
}

/** Yozilgan ovozni (webm/mp4/ogg) 16 kHz mono WAV fayliga aylantiradi. */
export async function toWav(blob) {
  const ctx = new (window.AudioContext || window.webkitAudioContext)()
  try {
    const decoded = await ctx.decodeAudioData(await blob.arrayBuffer())
    const rate = 16000
    const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(decoded.duration * rate)), rate)
    const source = offline.createBufferSource()
    source.buffer = decoded
    source.connect(offline.destination)
    source.start()
    const samples = (await offline.startRendering()).getChannelData(0)
    const view = new DataView(new ArrayBuffer(44 + samples.length * 2))
    const text = (o, s) => [...s].forEach((c, i) => view.setUint8(o + i, c.charCodeAt(0)))
    text(0, 'RIFF'); view.setUint32(4, 36 + samples.length * 2, true); text(8, 'WAVEfmt ')
    view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true)
    view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true)
    text(36, 'data'); view.setUint32(40, samples.length * 2, true)
    samples.forEach((s, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 0x7fff, true))
    return new File([view], 'voice.wav', { type: 'audio/wav' })
  } finally { ctx.close() }
}

/** Mikrofon/kamera xatosini tilga mos kalitga aylantiradi (assistant.err.*). */
export function mediaErrorKey(e, kind) {
  if (!window.isSecureContext || !navigator.mediaDevices) return 'insecure'
  if (e?.name === 'NotAllowedError' || e?.name === 'SecurityError') return `${kind}Denied`
  if (e?.name === 'NotFoundError' || e?.name === 'OverconstrainedError') return `${kind}Missing`
  return `${kind}Failed`
}
