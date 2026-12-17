import { useRef, useState } from 'react'
import { Camera, Leaf, RotateCcw, Upload } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import { usePoll } from '../../hooks'
import { compressImage, findSpots } from '../../lib/media'
import AuthImage from '../../components/AuthImage'
import CameraCapture from '../../components/CameraCapture'
import DiagnosisCard from '../../components/DiagnosisCard'
import Reveal from '../../components/Reveal'
import Scanner from '../../components/Scanner'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime, pct } from '../../format'

const SEV = { low: 'ok', medium: 'warn', high: 'bad' }

/** Rasm yuklab yoki kamera bilan olib AI diagnoz qilish + tarix (rasm, sana, natija, agronom javobi). */
export default function Diagnoses({ id }) {
  const { t, i18n } = useTranslation()
  const history = usePoll(`/api/farmers/${id}/diagnoses`)
  const fields = usePoll(`/api/farmers/${id}/fields`, 60000)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [fieldId, setFieldId] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [fresh, setFresh] = useState(null)
  const [camera, setCamera] = useState(false)
  const [spots, setSpots] = useState([])
  const [drag, setDrag] = useState(false)
  const input = useRef()

  const pick = (f) => {
    if (!f) return
    if (!f.type.startsWith('image/')) return setError(t('assistant.err.notImage'))
    setError(''); setFresh(null); setSpots([]); setFile(f)
    setPreview((old) => { old && URL.revokeObjectURL(old); return URL.createObjectURL(f) })
  }
  const reset = () => { setSpots([]); setFile(null); setPreview(null); setFresh(null); setError('') }

  const submit = async () => {
    setError(''); setBusy(true); setFresh(null)
    const form = new FormData()
    form.append('image', await compressImage(file))
    form.append('lang', i18n.language)
    if (fieldId) form.append('field_id', fieldId)
    try {
      const res = await api.post(`/api/farmers/${id}/diagnoses`, form, { quiet: true })
      if (res.disease !== "sog'lom" && res.disease !== "o'simlik topilmadi") setSpots(await findSpots(file))
      setFresh(res)
      history.reload()
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <div className="grid items-start gap-6 lg:grid-cols-2">
      <div className="card space-y-4">
        <h2 className="text-lg">{t('doctor.title')}</h2>
        {busy ? <Scanner file={file} className="h-64" /> : preview ? (
          <div>
            <div className="relative h-64 w-full overflow-hidden rounded-2xl">
              <img src={preview} alt="" className="h-full w-full object-cover" />
              {fresh && spots.map((s, i) => <i key={i} className="hot-spot" style={{ left: `${s.x}%`, top: `${s.y}%`, animationDelay: `${i * 0.2}s` }} />)}
            </div>
            {fresh && spots.length > 0 && <p className="mt-1.5 text-center text-xs text-muted">{t('doctor.spotsNote')}</p>}
          </div>
        ) : (
          <div onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]) }}
            className={`flex flex-col items-center gap-3 rounded-2xl border-2 border-dashed p-8 text-center text-sm text-muted transition ${drag ? 'border-primary bg-primary-light' : 'border-ink/10'}`}>
            <Upload size={24} className="text-brand" />
            <p>{t('doctor.drop')}</p>
            <div className="flex flex-wrap justify-center gap-2">
              <button type="button" onClick={() => setCamera(true)} className="btn-primary"><Camera size={16} />{t('doctor.takePhoto')}</button>
              <button type="button" onClick={() => input.current.click()} className="btn-ghost"><Upload size={16} />{t('doctor.upload')}</button>
            </div>
            <input ref={input} type="file" accept="image/*" className="hidden" onChange={(e) => { pick(e.target.files[0]); e.target.value = '' }} />
          </div>
        )}
        {file && !fresh && !busy && fields.data?.length > 0 && (
          <select className="input" value={fieldId} onChange={(e) => setFieldId(e.target.value)} aria-label={t('common.field')}>
            <option value="">{t('doctor.fieldOpt')}</option>{fields.data.map((f) => <option key={f.id} value={f.id}>{f.name} · {tr('crop', f.crop)}</option>)}
          </select>
        )}
        <ErrorNote text={error} />
        {file && !busy && (
          <div className="flex flex-wrap gap-2">
            {!fresh && <button onClick={submit} className="btn-primary"><Leaf size={16} />{t('doctor.analyze')}</button>}
            <button onClick={reset} className="btn-ghost"><RotateCcw size={16} />{t('doctor.retake')}</button>
          </div>
        )}
        {fresh && <Reveal inView={false} delay={spots.length ? 0.8 : 0.1} className="rounded-xl border border-primary/20 p-4"><DiagnosisCard d={fresh} /></Reveal>}
      </div>

      <div className="card">
        <h2 className="text-lg">{t('doctor.history')}</h2>
        <ErrorNote text={history.error} />
        {!history.data ? <Skeleton className="mt-4 h-32" /> : history.data.length === 0 ? (
          <Empty icon={Leaf} text={t('doctor.empty')} action={{ label: t('doctor.takePhoto'), icon: Camera, onClick: () => setCamera(true) }} />
        ) : (
          <ul className="mt-4 divide-y divide-ink/5">
            {history.data.map((d) => (
              <li key={d.id} className="flex gap-3 py-3 text-sm">
                {d.has_image
                  ? <AuthImage src={`/api/farmers/${id}/diagnoses/${d.id}/image`} alt={d.disease} className="h-16 w-16 shrink-0 rounded-xl" />
                  : <span className="icon-chip h-16 w-16 shrink-0 !rounded-xl"><Leaf size={20} /></span>}
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div><p className="font-semibold capitalize">{d.disease}</p><p className="text-muted">{tr('crop', d.crop)} · {dateTime(d.created_at)}</p></div>
                    <span className="flex items-center gap-2">
                      {d.agronomist_confirmed ? <Badge tone="ok">{t('doctor.confirmed')}</Badge> : d.escalate && <Badge tone="warn">{t('doctor.sentToAgro')}</Badge>}
                      <Badge tone={SEV[d.severity]}>{pct(d.confidence)}</Badge>
                    </span>
                  </div>
                  {d.agronomist_reply && <p className="mt-2 rounded-xl bg-primary-light p-3"><b>{t('doctor.agroReply')}:</b> {d.agronomist_reply}</p>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
      {camera && <CameraCapture onClose={() => setCamera(false)} onCapture={(f) => { setCamera(false); pick(f) }} />}
    </div>
  )
}
