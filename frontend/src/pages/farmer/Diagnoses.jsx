import { useRef, useState } from 'react'
import { Camera, Leaf, Gift, TriangleAlert, Upload } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime, pct } from '../../format'

const SEV = { low: 'ok', medium: 'warn', high: 'bad' }

/** Diagnoz natijasi kartasi (kasallik, ishonch, harakatlar, chegirma). */
function Result({ d, offer, alert }) {
  const { t } = useTranslation()
  const tone = SEV[d.severity] || 'muted'
  const label = tr('severity', d.severity)
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="text-lg">{d.disease}</h3><Badge tone={tone}>{label}</Badge><Badge>{t('doctor.confidence', { p: pct(d.confidence) })}</Badge>
      </div>
      <p className="text-sm text-muted">{tr('crop', d.crop)}{d.field_name ? ` · ${d.field_name}` : ''}</p>
      {d.actions.length > 0 && <ul className="list-disc space-y-1 pl-5 text-sm">{d.actions.map((a) => <li key={a}>{a}</li>)}</ul>}
      {d.escalate && <p className="flex items-center gap-2 text-sm text-warn"><TriangleAlert size={16} />{t('doctor.escalate')}</p>}
      {alert && <p className="text-sm text-bad">{alert.message}</p>}
      {offer && <p className="flex items-center gap-2 rounded-xl bg-primary-light p-3 text-sm"><Gift size={16} className="shrink-0 text-brand" />{offer.message}</p>}
    </div>
  )
}

/** Rasm yuklab AI diagnoz qilish + tarix. */
export default function Diagnoses({ id }) {
  const { t } = useTranslation()
  const history = usePoll(`/api/farmers/${id}/diagnoses`)
  const fields = usePoll(`/api/farmers/${id}/fields`, 60000)
  const [file, setFile] = useState(null)
  const [fieldId, setFieldId] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [fresh, setFresh] = useState(null)
  const input = useRef()

  const submit = async (e) => {
    e.preventDefault()
    setError(''); setBusy(true); setFresh(null)
    const form = new FormData()
    form.append('image', file)
    if (fieldId) form.append('field_id', fieldId)
    try {
      setFresh(await api.post(`/api/farmers/${id}/diagnoses`, form))
      setFile(null); input.current.value = ''; history.reload()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={submit} className="card space-y-4">
        <h2 className="text-lg">{t('doctor.title')}</h2>
        <label className="flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed border-ink/10 p-6 text-center text-sm text-muted transition hover:border-primary">
          <Upload size={22} className="text-brand" />{file ? file.name : t('doctor.choose')}
          <input ref={input} type="file" accept="image/*" className="hidden" onChange={(e) => setFile(e.target.files[0] || null)} />
        </label>
        {fields.data?.length > 0 && (
          <select className="input" value={fieldId} onChange={(e) => setFieldId(e.target.value)} aria-label={t('common.field')}>
            <option value="">{t('doctor.fieldOpt')}</option>{fields.data.map((f) => <option key={f.id} value={f.id}>{f.name} · {tr('crop', f.crop)}</option>)}
          </select>
        )}
        <ErrorNote text={error} />
        <button className="btn-primary w-full sm:w-auto" disabled={!file || busy}><Camera size={16} />{busy ? t('doctor.analyzing') : t('doctor.analyze')}</button>
        {fresh && <Reveal inView={false} className="rounded-xl border border-primary/20 p-4"><Result d={fresh} offer={fresh.partner_offer} alert={fresh.alert} /></Reveal>}
      </form>

      <div className="card">
        <h2 className="text-lg">{t('doctor.history')}</h2>
        <ErrorNote text={history.error} />
        {!history.data ? <Skeleton className="mt-4 h-32" /> : history.data.length === 0 ? (
          <Empty icon={Leaf} text={t('doctor.empty')} />
        ) : (
          <ul className="mt-4 divide-y divide-ink/5">
            {history.data.map((d) => (
              <li key={d.id} className="py-3 text-sm">
                <div className="flex items-center justify-between gap-3">
                  <div><p className="font-semibold">{d.disease}</p><p className="text-muted">{tr('crop', d.crop)} · {dateTime(d.created_at)}</p></div>
                  <span className="flex items-center gap-2">
                    {d.agronomist_confirmed ? <Badge tone="ok">{t('doctor.confirmed')}</Badge> : d.escalate && <Badge tone="warn">{t('doctor.sentToAgro')}</Badge>}
                    <Badge tone={SEV[d.severity]}>{pct(d.confidence)}</Badge>
                  </span>
                </div>
                {d.agronomist_reply && <p className="mt-2 rounded-xl bg-primary-light p-3"><b>{t('doctor.agroReply')}:</b> {d.agronomist_reply}</p>}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
