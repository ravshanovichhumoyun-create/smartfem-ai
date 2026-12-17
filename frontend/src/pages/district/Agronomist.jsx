import { useState } from 'react'
import { CheckCircle2, Send, Stethoscope } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import AuthImage from '../../components/AuthImage'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime, pct } from '../../format'

const SEV = { low: 'ok', medium: 'warn', high: 'bad' }

/** Agronom navbati: ishonchi past (<0.75) yoki escalate diagnozlar. Javob bot orqali fermerga boradi. */
export default function Agronomist() {
  const { t } = useTranslation()
  const [tab, setTab] = useState('pending')
  const { data, error, reload } = usePoll(`/api/district/agronomist?status=${tab}`)
  return (
    <div className="space-y-6">
      <h2 className="text-lg">{t('nav.dAgro')}</h2>
      <div role="tablist" className="inline-flex rounded-xl bg-ink/5 p-1 text-sm font-semibold">
        {['pending', 'answered'].map((id) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
            className={`rounded-lg px-4 py-2 transition ${tab === id ? 'bg-surface text-text shadow-sm' : 'text-muted hover:text-text'}`}>
            {t(`dp.ag_${id}`)}{id === 'pending' && data?.pending > 0 ? ` (${data.pending})` : ''}
          </button>
        ))}
      </div>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-48" /> : data.items.length === 0 ? <div className="card"><Empty icon={Stethoscope} text={t(`dp.ag_empty_${tab}`)} /></div> : data.items.map((d) => <Case key={d.id} d={d} onSaved={reload} />)}
    </div>
  )
}

/** Bitta diagnoz: rasm, AI javobi va agronom javobi formasi. */
function Case({ d, onSaved }) {
  const { t } = useTranslation()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [note, setNote] = useState('')

  const send = async (e) => {
    e.preventDefault()
    setErr(''); setBusy(true)
    try {
      const r = await api.post(`/api/district/agronomist/${d.id}/reply`, { text })
      setNote(r.delivered ? t('dp.replySent') : t('dp.replySavedNoTg'))
      onSaved()
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  return (
    <div className="card grid gap-5 sm:grid-cols-[180px_1fr]">
      {d.has_image ? <AuthImage src={`/api/district/agronomist/${d.id}/image`} alt={d.disease} className="h-44 w-full rounded-xl sm:h-full sm:min-h-44" />
        : <div className="grid h-32 place-items-center rounded-xl bg-ink/5 text-xs text-muted sm:h-full">{t('dp.noImage')}</div>}
      <div className="min-w-0 space-y-3 text-sm">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-lg">{tr('disease', d.disease)}</h3>
          <Badge tone={SEV[d.severity]}>{tr('severity', d.severity)}</Badge>
          <Badge tone={d.confidence < 0.75 ? 'warn' : 'muted'}>{t('doctor.confidence', { p: pct(d.confidence) })}</Badge>
        </div>
        <p className="text-muted">
          {d.farmer_name} · <a href={`tel:${d.phone}`} className="font-semibold text-brand">{d.phone}</a> · {tr('crop', d.crop)}{d.field ? ` · ${d.field}` : ''} · {dateTime(d.created_at)}
        </p>
        {d.explanation && <p className="rounded-xl bg-primary-light p-3"><b>{t('dp.aiSays')}: </b>{d.explanation}</p>}
        {d.actions.length > 0 && <ul className="list-disc space-y-1 pl-5 text-muted">{d.actions.map((a) => <li key={a}>{a}</li>)}</ul>}
        {d.status === 'answered' ? (
          <div className="rounded-xl border border-ok/30 bg-ok/10 p-3">
            <p className="flex items-center gap-2 font-semibold text-ok"><CheckCircle2 size={16} />{t('dp.confirmed')} · {d.reviewer} · {d.reviewed_at && dateTime(d.reviewed_at)}</p>
            <p className="mt-1 whitespace-pre-wrap">{d.reply}</p>
          </div>
        ) : (
          <form onSubmit={send} className="space-y-3">
            <textarea className="input min-h-24" value={text} onChange={(e) => setText(e.target.value)} minLength={3} maxLength={1500} required
              placeholder={t('dp.replyPlaceholder')} aria-label={t('dp.replyPlaceholder')} />
            <ErrorNote text={err} />
            {note && <p className="text-sm text-ok">{note}</p>}
            <button className="btn-primary" disabled={busy || text.trim().length < 3}><Send size={16} />{t('dp.reply')}</button>
          </form>
        )}
      </div>
    </div>
  )
}
