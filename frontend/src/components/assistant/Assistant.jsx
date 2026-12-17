import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { Image as ImageIcon, Mic, Trash2, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { compressImage } from '../../lib/media'
import AuthImage from '../AuthImage'
import CameraCapture from '../CameraCapture'
import DiagnosisCard from '../DiagnosisCard'
import Scanner from '../Scanner'
import { ErrorNote } from '../ui'
import { ActivityCard, ExpenseCard, IrrigationCard } from './Cards'
import Composer from './Composer'

let tmpId = 0

/** Bitta xabar pufagi. */
function Bubble({ msg, fields, onState }) {
  const { t } = useTranslation()
  const mine = msg.role === 'user'
  let body
  if (mine) {
    body = (
      <>
        {msg.kind === 'image' && (msg.localUrl
          ? <img src={msg.localUrl} alt="" className="mb-1 max-h-48 w-full rounded-xl object-cover" />
          : msg.has_image && <AuthImage src={`/api/ai/assistant/messages/${msg.id}/image`} alt="" className="mb-1 h-40 w-full rounded-xl" />)}
        {msg.kind === 'voice' && <span className="mb-0.5 flex items-center gap-1.5 text-xs opacity-80"><Mic size={13} />{t('assistant.voice')}</span>}
        {msg.text && <p className="whitespace-pre-wrap break-words">{msg.text}</p>}
      </>
    )
  } else if (msg.kind === 'activity') body = <ActivityCard msg={msg} fields={fields} onState={onState} />
  else if (msg.kind === 'expense') body = <ExpenseCard msg={msg} fields={fields} onState={onState} />
  else if (msg.kind === 'irrigation') body = <IrrigationCard msg={msg} />
  else if (msg.kind === 'diagnosis') body = <DiagnosisCard d={msg.card} />
  else if (msg.kind === 'error') body = <p className="text-bad">{msg.text}</p>
  else if (msg.kind === 'pending') body = msg.scanFile ? <Scanner file={msg.scanFile} className="h-44" /> : <p className="text-muted">{t('doctor.analyzing')}</p>
  else body = (
    <>
      <p className="whitespace-pre-wrap">{msg.text}</p>
      {msg.card?.escalate && <p className="mt-2 text-xs text-warn">{t('assistant.lowConfidence')}</p>}
    </>
  )
  return (
    <div className={`flex ${mine ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-sm ${mine ? 'rounded-br-md bg-primary text-white' : 'rounded-bl-md border border-primary/15 bg-surface shadow-sm'}`}>{body}</div>
    </div>
  )
}

/** Fermer panelining har sahifasidagi AI yordamchi: suzuvchi tugma + chat oynasi (telefonda butun ekran). */
export default function Assistant({ farmerId }) {
  const { t, i18n } = useTranslation()
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState([])
  const [loaded, setLoaded] = useState(false)
  const [fields, setFields] = useState([])
  const [busy, setBusy] = useState(false)
  const [camera, setCamera] = useState(false)
  const [error, setError] = useState('')
  const end = useRef()

  useEffect(() => {
    if (!open || loaded) return
    api.get('/api/ai/assistant/messages').then((m) => { setMessages(m); setLoaded(true) }).catch((e) => setError(e.message))
    api.get(`/api/farmers/${farmerId}/fields`).then(setFields).catch(() => {})
  }, [open, loaded, farmerId])
  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [messages, open])
  useEffect(() => {
    if (!open) return undefined
    const onKey = (e) => e.key === 'Escape' && !camera && setOpen(false)
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, camera])

  /** Xabarni yuboradi: darhol o'zingizniki ko'rinadi, javob kelguncha "tahlil qilinyapti". */
  const send = useCallback(async ({ text, audio, image }) => {
    setError(''); setBusy(true)
    const id = `tmp${++tmpId}`
    const file = image ? await compressImage(image) : null
    const mine = { id, role: 'user', kind: image ? 'image' : audio ? 'voice' : 'text', text, localUrl: file && URL.createObjectURL(file) }
    const wait = { id: `${id}w`, role: 'assistant', kind: 'pending', scanFile: file }
    setMessages((m) => [...m, mine, wait])
    const form = new FormData()
    if (text) form.append('text', text)
    if (audio) form.append('audio', audio)
    if (file) form.append('image', file)
    form.append('lang', i18n.language)
    try {
      const r = await api.post('/api/ai/assistant', form, { quiet: true })
      setMessages((m) => [...m.filter((x) => x.id !== id && x.id !== wait.id), { ...r.user_message, localUrl: mine.localUrl }, r.reply])
    } catch (e) {
      setMessages((m) => [...m.filter((x) => x.id !== wait.id), { id: `${id}e`, role: 'assistant', kind: 'error', text: e.message }])
    } finally { setBusy(false) }
  }, [i18n.language])

  const setCard = (id, card) => setMessages((m) => m.map((x) => (x.id === id ? { ...x, card } : x)))
  const clear = async () => { await api.del('/api/ai/assistant/messages', { quiet: true }).catch(() => {}); setMessages([]) }
  const examples = t('assistant.examples', { returnObjects: true })

  return (
    <>
      {!open && (
        <button onClick={() => setOpen(true)} aria-label={t('assistant.open')} title={t('assistant.open')}
          className="fab-pulse fixed bottom-[calc(4.5rem+env(safe-area-inset-bottom))] right-3 z-40 grid h-12 w-12 place-items-center rounded-full bg-forest shadow-lg shadow-forest/30 ring-2 ring-white/40 transition hover:-translate-y-px md:bottom-6 md:right-6 md:h-14 md:w-14">
          <img src="/logo-round.png" alt="" className="h-10 w-10 rounded-full md:h-12 md:w-12" />
        </button>
      )}
      <AnimatePresence>
        {open && (
          <motion.section role="dialog" aria-label={t('assistant.title')}
            initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 8 }} transition={{ duration: 0.2, ease: 'easeOut' }}
            className="fixed inset-0 z-[60] flex flex-col bg-bg md:inset-auto md:bottom-6 md:right-6 md:h-[min(680px,calc(100vh-3rem))] md:w-[400px] md:overflow-hidden md:rounded-2xl md:border md:border-primary/20 md:shadow-2xl md:shadow-forest/25">
            <header className="flex items-center gap-3 bg-gradient-to-r from-forest to-primary px-4 py-3 text-white">
              <img src="/logo-round.png" alt="" className="h-9 w-9 rounded-full ring-2 ring-white/30" />
              <h2 className="flex-1 text-base font-bold">{t('assistant.title')}</h2>
              {messages.length > 0 && <button onClick={clear} aria-label={t('assistant.clear')} title={t('assistant.clear')} className="rounded-lg p-2 text-white/80 hover:bg-white/10"><Trash2 size={17} /></button>}
              <button onClick={() => setOpen(false)} aria-label={t('common.close')} className="rounded-lg p-2 text-white/80 hover:bg-white/10"><X size={19} /></button>
            </header>
            <div className="flex-1 space-y-3 overflow-y-auto p-4">
              {messages.length === 0 && loaded && (
                <div className="space-y-3 pt-4 text-center text-sm text-muted">
                  <span className="icon-chip mx-auto h-12 w-12 !rounded-full"><ImageIcon size={22} /></span>
                  <p>{t('assistant.welcome')}</p>
                  <div className="flex flex-col gap-2">
                    {Array.isArray(examples) && examples.map((x) => <button key={x} onClick={() => send({ text: x })} disabled={busy} className="rounded-xl border border-primary/20 bg-surface px-3 py-2 text-left text-text transition hover:border-primary/50">{x}</button>)}
                  </div>
                </div>
              )}
              {messages.map((m) => <Bubble key={m.id} msg={m} fields={fields} onState={setCard} />)}
              <div ref={end} />
            </div>
            {error && <div className="px-3 pb-2"><ErrorNote text={error} /></div>}
            <Composer disabled={busy} onSend={send} onCamera={() => setCamera(true)} onError={setError} />
          </motion.section>
        )}
      </AnimatePresence>
      {camera && <CameraCapture onClose={() => setCamera(false)} onCapture={(f) => { setCamera(false); send({ image: f }) }} />}
    </>
  )
}
