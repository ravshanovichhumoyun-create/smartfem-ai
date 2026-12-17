import { useState } from 'react'
import { Download, FileText, Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import { usePoll } from '../../hooks'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { monthLong } from '../../format'

const STATUS = { draft: 'muted', submitted: 'warn', approved: 'ok', returned: 'bad' }

/** Oylik hisobot: yaratish, tumanga yuborish, Agroportal formatida CSV/PDF (moliyasiz). */
export default function Reports({ id }) {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll(`/api/farmers/${id}/reports`)
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')

  const act = (key, fn) => async () => {
    setErr(''); setBusy(key)
    try { await fn(); reload() } catch (e) { setErr(e.message) } finally { setBusy('') }
  }
  const create = act('draft', () => api.post(`/api/farmers/${id}/reports/draft`, {}))

  return (
    <div className="space-y-6">
      <div className="card flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg">{t('reports.title')}</h2>
        <button className="btn-primary" onClick={create} disabled={busy === 'draft'}><FileText size={16} />{t('reports.create')}</button>
      </div>
      <ErrorNote text={err || error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? (
        <div className="card"><Empty icon={FileText} text={t('reports.empty')} /></div>
      ) : data.map((r) => {
        const tone = STATUS[r.status] || 'muted'
        const label = tr('reportStatus', r.status)
        const s = r.summary
        const canSubmit = r.status === 'draft' || r.status === 'returned'
        return (
          <div key={r.id} className="card space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-lg">{monthLong(r.period)}</h3><Badge tone={tone}>{label}</Badge>
            </div>
            <div className="grid grid-cols-3 gap-3 text-center">
              {[[t('reports.fields'), s.totals.fields], [t('reports.area'), s.totals.area_ha], [t('reports.works'), s.totals.activities]].map(([k, v]) => (
                <div key={k} className="rounded-xl bg-primary-light p-3"><p className="text-xl font-bold">{v}</p><p className="text-xs text-muted">{k}</p></div>
              ))}
            </div>
            {r.review_note && <p className="rounded-xl bg-warn/15 p-3 text-sm"><b>{t('reports.districtNote')}:</b> {r.review_note}</p>}
            <ul className="divide-y divide-ink/5 text-sm">
              {s.fields.map((f) => (
                <li key={f.name} className="flex justify-between gap-3 py-2"><span>{f.name} · {tr('crop', f.crop)}</span><span className="text-muted">{f.area_ha} {t('common.ga')} · {f.expected_yield_t ?? '–'} {t('common.ton')}</span></li>
              ))}
            </ul>
            <div className="flex flex-wrap gap-3">
              {canSubmit && <button className="btn-accent" disabled={busy === `s${r.id}`} onClick={act(`s${r.id}`, () => api.post(`/api/reports/${r.id}/submit`, {}, { ok: 'toast.sent' }))}><Send size={16} />{t('reports.submit')}</button>}
              {['csv', 'pdf'].map((f) => (
                <button key={f} className="btn-ghost" disabled={busy === `${f}${r.id}`}
                  onClick={act(`${f}${r.id}`, () => api.download(`/api/reports/${r.id}/export?format=${f}`, `hisobot_${r.period}.${f}`))}>
                  <Download size={16} />{t('reports.export', { format: f.toUpperCase() })}
                </button>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}
