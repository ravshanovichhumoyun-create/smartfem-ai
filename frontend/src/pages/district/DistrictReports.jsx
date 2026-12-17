import { useState } from 'react'
import { Check, Download, FileText, Undo2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import FormModal, { Row } from '../../components/FormModal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime, monthLong } from '../../format'

const TONE = { submitted: 'warn', approved: 'ok', returned: 'bad' }

/** Fermerlardan kelgan hisobotlar (moliyasiz): tasdiqlash, izoh bilan qaytarish, CSV/PDF va tasdiqlanganlar CSV si. */
export default function DistrictReports() {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/district/reports')
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')
  const [returning, setReturning] = useState(null)

  const act = (key, fn) => async () => {
    setErr(''); setBusy(key)
    try { await fn(); reload() } catch (e) { setErr(e.message) } finally { setBusy('') }
  }
  const approved = data?.filter((r) => r.status === 'approved').length || 0

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg">{t('district.reports')}</h2>
        <button className="btn-primary" disabled={approved === 0 || busy === 'all'}
          onClick={act('all', () => api.download('/api/district/reports/export', 'agroportal_tuman.csv'))}>
          <Download size={16} />{t('dp.exportApproved', { n: approved })}
        </button>
      </div>
      <ErrorNote text={err || error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? (
        <div className="card"><Empty icon={FileText} text={t('district.noReports')} /></div>
      ) : data.map((r) => (
        <div key={r.id} className="card space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="min-w-0"><h3 className="text-base">{r.farmer_name}</h3><p className="text-sm text-muted">{r.farm_name} · {monthLong(r.period)}</p></div>
            <Badge tone={TONE[r.status]}>{tr('reportStatus', r.status)}</Badge>
          </div>
          <div className="grid grid-cols-3 gap-3 text-center">
            {[[t('district.fields'), r.summary.totals.fields], [t('district.area'), r.summary.totals.area_ha], [t('district.works'), r.summary.totals.activities]].map(([k, v]) => (
              <div key={k} className="rounded-xl bg-primary-light p-3"><p className="text-xl font-bold">{v}</p><p className="text-xs text-muted">{k}</p></div>
            ))}
          </div>
          {r.review_note && <p className="rounded-xl bg-ink/5 p-3 text-sm"><b>{t('dp.note')}:</b> {r.review_note}{r.reviewed_at && <span className="text-muted"> · {dateTime(r.reviewed_at)}</span>}</p>}
          <div className="flex flex-wrap gap-3">
            {r.status === 'submitted' && (
              <>
                <button className="btn-primary" disabled={busy === `a${r.id}`} onClick={act(`a${r.id}`, () => api.post(`/api/district/reports/${r.id}/review`, { action: 'approve' }))}><Check size={16} />{t('district.approve')}</button>
                <button className="btn-ghost" onClick={() => setReturning(r)}><Undo2 size={16} />{t('district.return')}</button>
              </>
            )}
            {['csv', 'pdf'].map((f) => (
              <button key={f} className="btn-ghost" disabled={busy === `${f}${r.id}`}
                onClick={act(`${f}${r.id}`, () => api.download(`/api/reports/${r.id}/export?format=${f}`, `hisobot_${r.period}.${f}`))}>
                <Download size={16} />{f.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      ))}
      {returning && <ReturnForm r={returning} onClose={() => setReturning(null)} onDone={() => { setReturning(null); reload() }} />}
    </div>
  )
}

/** Hisobotni izoh bilan qaytarish: izoh fermerga Telegramda boradi. */
function ReturnForm({ r, onClose, onDone }) {
  const { t } = useTranslation()
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const submit = async (e) => {
    e.preventDefault()
    setErr(''); setBusy(true)
    try { await api.post(`/api/district/reports/${r.id}/review`, { action: 'return', note }); onDone() } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <FormModal title={`${t('district.return')}: ${r.farmer_name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Row label={t('dp.note')}><textarea className="input min-h-28" value={note} maxLength={500} required minLength={3} autoFocus onChange={(e) => setNote(e.target.value)} placeholder={t('dp.returnPlaceholder')} /></Row>
        <p className="text-xs text-muted">{t('dp.returnHint')}</p>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy || note.trim().length < 3}><Undo2 size={16} />{t('district.return')}</button>
      </form>
    </FormModal>
  )
}
