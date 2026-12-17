import { useEffect, useRef, useState } from 'react'
import { Camera, Image as ImageIcon, Mic, Send, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { MAX_SECONDS, useRecorder } from '../../lib/useRecorder'

const fmt = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`

/** Yozish paneli: matn, 🎤 (to'lqin + taymer), 📷 kamera, 🖼 rasm. onSend({text|audio|image}). */
export default function Composer({ disabled, onSend, onCamera, onError }) {
  const { t } = useTranslation()
  const [text, setText] = useState('')
  const gallery = useRef()
  const { rec, start, stop, cancel } = useRecorder()

  const submit = (e) => {
    e?.preventDefault()
    const v = text.trim()
    if (!v || disabled) return
    setText('')
    onSend({ text: v })
  }
  const record = async () => {
    const err = await start()
    if (err) onError(t(`assistant.err.${err}`))
  }
  const finish = async () => {
    const audio = await stop()
    if (audio) onSend({ audio })
  }
  useEffect(() => { if (rec.on && rec.seconds >= MAX_SECONDS) finish() }, [rec.on, rec.seconds]) // eslint-disable-line react-hooks/exhaustive-deps

  if (rec.on) {
    return (
      <div className="flex items-center gap-3 border-t border-primary/15 p-3">
        <button onClick={cancel} aria-label={t('common.cancel')} className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-ink/5 text-muted"><X size={18} /></button>
        <span className="h-2.5 w-2.5 shrink-0 rounded-full bg-bad motion-safe:animate-pulse" />
        <span className="w-10 shrink-0 text-sm font-semibold tabular-nums">{fmt(rec.seconds)}</span>
        <div className="flex h-8 min-w-0 flex-1 items-center justify-center gap-[3px]" aria-hidden>
          {rec.levels.map((l, i) => <i key={i} className="w-1 origin-center rounded-full bg-primary transition-transform duration-100 motion-reduce:transition-none" style={{ height: '100%', transform: `scaleY(${l})` }} />)}
        </div>
        <button onClick={finish} aria-label={t('assistant.send')} className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-primary text-white"><Send size={17} /></button>
      </div>
    )
  }
  return (
    <form onSubmit={submit} className="flex items-end gap-1.5 border-t border-primary/15 p-3">
      <button type="button" onClick={onCamera} disabled={disabled} aria-label={t('assistant.camera')} title={t('assistant.camera')}
        className="grid h-10 w-10 shrink-0 place-items-center rounded-full text-brand transition hover:bg-primary-light disabled:opacity-40"><Camera size={20} /></button>
      <button type="button" onClick={() => gallery.current.click()} disabled={disabled} aria-label={t('assistant.gallery')} title={t('assistant.gallery')}
        className="grid h-10 w-10 shrink-0 place-items-center rounded-full text-brand transition hover:bg-primary-light disabled:opacity-40"><ImageIcon size={20} /></button>
      <input ref={gallery} type="file" accept="image/*" className="hidden"
        onChange={(e) => { const f = e.target.files[0]; e.target.value = ''; f && onSend({ image: f }) }} />
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={1} maxLength={2000} placeholder={t('assistant.placeholder')}
        onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) submit(e) }}
        className="input max-h-28 min-h-[40px] flex-1 resize-none !rounded-2xl !py-2" />
      {text.trim() ? (
        <button type="submit" disabled={disabled} aria-label={t('assistant.send')} className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-primary text-white disabled:opacity-40"><Send size={17} /></button>
      ) : (
        <button type="button" onClick={record} disabled={disabled} aria-label={t('assistant.mic')} title={t('assistant.mic')}
          className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-primary text-white transition hover:brightness-110 disabled:opacity-40"><Mic size={18} /></button>
      )}
    </form>
  )
}
