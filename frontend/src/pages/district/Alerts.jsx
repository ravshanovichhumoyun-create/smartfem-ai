import { useState } from 'react'
import { CheckCheck, Eye, Lock, Megaphone, RotateCcw, ShieldCheck, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import Reveal from '../../components/Reveal'
import { dateTime } from '../../format'

const FILTERS = ['all', 'open', 'seen', 'action', 'closed']
const TONE = { open: 'bad', seen: 'warn', action: 'primary', closed: 'ok' }

/** Ogohlantirishlar sahifasi: tarix, holat (yangi / ko'rildi / chora ko'rildi / yopildi) va izoh. */
export default function Alerts({ notify }) {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/district/alerts')
  const [filter, setFilter] = useState('all')
  const list = data?.alerts.filter((a) => filter === 'all' || a.status === filter) || []
  const count = (f) => (f === 'all' ? data?.alerts.length : data?.alerts.filter((a) => a.status === f).length) ?? 0

  return (
    <div className="space-y-6">
      <h2 className="text-lg">{t('district.alerts')}</h2>
      <div className="flex flex-wrap gap-2" role="tablist">
        {FILTERS.map((f) => (
          <button key={f} role="tab" aria-selected={filter === f} onClick={() => setFilter(f)}
            className={`rounded-full border px-3 py-1.5 text-sm font-semibold transition ${filter === f ? 'border-primary bg-primary-light text-brand' : 'border-ink/10 text-muted hover:text-text'}`}>
            {t(`dp.as_${f}`)} <span className="opacity-60">{count(f)}</span>
          </button>
        ))}
      </div>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-40" /> : (
        <>
          {list.length === 0 && <div className="card"><Empty icon={ShieldCheck} text={t('district.noAlerts')} /></div>}
          {list.map((a) => <AlertCard key={a.id} a={a} onSaved={reload} notify={notify} />)}
          {filter === 'all' && data.watch.map((w) => (
            <div key={w.disease} className="card flex items-center gap-3 !p-4 text-sm">
              <Eye className="shrink-0 text-ok" size={18} />
              <p className="flex-1">{t('district.watchText', { disease: tr('disease', w.disease), count: w.farmers_count, limit: data.threshold })}</p>
              <Badge tone="ok">{t('district.watch')}</Badge>
            </div>
          ))}
        </>
      )}
    </div>
  )
}

/** Bitta ogohlantirish: matn, holat tugmalari, izoh. */
function AlertCard({ a, onSaved, notify }) {
  const { t } = useTranslation()
  const [note, setNote] = useState(a.note || '')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const text = a.disease ? t('dp.alertText', { count: a.farmers_count || '', disease: tr('disease', a.disease) }) : a.message
  const set = async (status) => {
    setErr(''); setBusy(true)
    try { await api.patch(`/api/district/alerts/${a.id}`, { status, note }); onSaved() } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  const closed = a.status === 'closed'

  return (
    <Reveal inView={false} className="card space-y-3 !p-5">
      <div className="flex items-start gap-3">
        <TriangleAlert className={`mt-0.5 shrink-0 ${closed ? 'text-ok' : a.level === 'high' ? 'text-bad' : 'text-warn'}`} size={20} />
        <div className="min-w-0 flex-1">
          <p className="text-sm">{text}</p>
          <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
            <Badge tone={TONE[a.status]}>{t(`dp.as_${a.status}`)}</Badge>{dateTime(a.created_at)}
            {a.updated_at && <span>· {t('dp.updated')} {dateTime(a.updated_at)}</span>}
          </p>
        </div>
      </div>
      <input className="input" value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} placeholder={t('dp.notePlaceholder')} aria-label={t('dp.note')} />
      <ErrorNote text={err} />
      <div className="flex flex-wrap gap-2">
        {a.status === 'open' && <button className="btn-ghost !px-3 !py-1.5" disabled={busy} onClick={() => set('seen')}><Eye size={14} />{t('district.seen')}</button>}
        {(a.status === 'open' || a.status === 'seen') && <button className="btn-primary !px-3 !py-1.5" disabled={busy} onClick={() => set('action')}><CheckCheck size={14} />{t('district.resolved')}</button>}
        {!closed && <button className="btn-ghost !px-3 !py-1.5" disabled={busy} onClick={() => set('closed')}><Lock size={14} />{t('dp.close')}</button>}
        {closed && <button className="btn-ghost !px-3 !py-1.5" disabled={busy} onClick={() => set('open')}><RotateCcw size={14} />{t('dp.reopen')}</button>}
        {a.note !== note && !['open', 'seen'].includes(a.status) && !closed && <button className="btn-ghost !px-3 !py-1.5" disabled={busy} onClick={() => set(a.status)}>{t('dp.saveNote')}</button>}
        {!closed && a.disease && <button className="btn-ghost !px-3 !py-1.5" onClick={() => notify({ audience: 'alerted', disease: a.disease, message: a.message })}><Megaphone size={14} />{t('district.notify')}</button>}
      </div>
    </Reveal>
  )
}
