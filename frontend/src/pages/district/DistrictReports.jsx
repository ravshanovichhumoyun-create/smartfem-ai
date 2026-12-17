import { useState } from 'react'
import { Check, Download, FileText, Undo2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { monthLong } from '../../format'

const TONE = { submitted: 'warn', approved: 'ok', returned: 'bad' }

/** Fermerlardan kelgan hisobotlar (moliyasiz): tasdiqlash, qaytarish, CSV/PDF yuklab olish. */
export default function DistrictReports() {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/district/reports')
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')

  const act = (key, fn) => async () => {
    setErr(''); setBusy(key)
    try { await fn(); reload() } catch (e) { setErr(e.message) } finally { setBusy('') }
  }
  const review = (r, action) => act(`${action}${r.id}`, () => api.post(`/api/district/reports/${r.id}/review`, { action }))

  return (
    <div className="space-y-6">
      <h2 className="text-lg">{t('district.reports')}</h2>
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
          <div className="flex flex-wrap gap-3">
            {r.status === 'submitted' && (
              <>
                <button className="btn-primary" disabled={busy === `approve${r.id}`} onClick={review(r, 'approve')}><Check size={16} />{t('district.approve')}</button>
                <button className="btn-ghost" disabled={busy === `return${r.id}`} onClick={review(r, 'return')}><Undo2 size={16} />{t('district.return')}</button>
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
    </div>
  )
}
