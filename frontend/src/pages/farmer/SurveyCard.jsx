import { useState } from 'react'
import { CheckCircle2, ClipboardList } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import FormModal, { Row } from '../../components/FormModal'
import { DemoNote, ErrorNote } from '../../components/ui'

/** Forma: ekin tanlash + gektar. */
function SurveyForm({ id, survey, onClose, onSaved }) {
  const { t } = useTranslation()
  const [crop, setCrop] = useState(survey.answer?.crop || survey.crops[0])
  const [ha, setHa] = useState(survey.answer?.area_ha ?? '')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    if (!(Number(ha) > 0)) return setErr(t('survey.haError'))
    setErr(''); setBusy(true)
    try {
      await api.post(`/api/farmers/${id}/survey`, { crop, area_ha: Number(ha) }, { ok: 'toast.sent' })
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <FormModal title={t('survey.title')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Row label={t('survey.crop')}>
          <select className="input" value={crop} onChange={(e) => setCrop(e.target.value)}>{survey.crops.map((c) => <option key={c} value={c}>{tr('crop', c)}</option>)}</select>
        </Row>
        <Row label={t('survey.area')}><input type="number" min="0.1" step="0.1" required className="input" value={ha} onChange={(e) => setHa(e.target.value)} /></Row>
        <ErrorNote text={err} />
        <DemoNote />
        <button className="btn-primary w-full" disabled={busy}>{t('survey.send')}</button>
      </form>
    </FormModal>
  )
}

/** Bosh sahifadagi "Yangi so'rovnoma" kartasi. Javob berilgan bo'lsa, javob ko'rinadi (o'zgartirish mumkin). */
export default function SurveyCard({ id }) {
  const { t } = useTranslation()
  const { data, reload } = usePoll(`/api/farmers/${id}/survey`, 30000)
  const [open, setOpen] = useState(false)
  if (!data) return null
  const a = data.answer
  return (
    <div className="card flex flex-wrap items-center gap-4">
      <span className="icon-chip h-11 w-11">{a ? <CheckCircle2 size={22} /> : <ClipboardList size={22} />}</span>
      <div className="min-w-0 flex-1">
        <p className="text-xs font-semibold uppercase text-accent">{a ? t('survey.done') : t('survey.new')}</p>
        <p className="font-bold">{t('survey.title')}</p>
        {a && <p className="text-sm text-muted">{tr('crop', a.crop)} · {a.area_ha} {t('common.ga')}</p>}
      </div>
      <button className={a ? 'btn-ghost' : 'btn-primary'} onClick={() => setOpen(true)}>{a ? t('common.edit') : t('survey.answer')}</button>
      {open && <SurveyForm id={id} survey={data} onClose={() => setOpen(false)} onSaved={() => { setOpen(false); reload() }} />}
    </div>
  )
}
