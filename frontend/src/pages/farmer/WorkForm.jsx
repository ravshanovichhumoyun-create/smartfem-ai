import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import { usePoll } from '../../hooks'
import FormModal, { Row, todayStr } from '../../components/FormModal'
import { ErrorNote } from '../../components/ui'

const TYPES = ["sug'orish", "o'g'itlash", 'dorilash', 'kultivatsiya', "o'toq qilish", 'ekish', "hosil yig'ish", 'boshqa']
const UNITS = ['kg', 'litr', 'm³', 'ga', 'soat', 'kishi-kun', 'dona']

/** "+ Ish qo'shish" formasi: /api/activities orqali saqlanadi. Xarajat yozilsa, moliyaga ham tushadi. */
export default function WorkForm({ id, onClose, onSaved }) {
  const { t } = useTranslation()
  const { data: fields } = usePoll(`/api/farmers/${id}/fields`, 60000)
  const [f, setF] = useState({ date: todayStr(), field_id: '', type: TYPES[0], description: '', quantity: '', unit: 'kg', cost: '' })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    const qty = f.quantity === '' ? null : Number(f.quantity)
    try {
      await api.post('/api/activities', {
        type: f.type, description: f.description, date: f.date, field_id: f.field_id ? Number(f.field_id) : null,
        quantity: qty, unit: qty == null ? null : f.unit, cost_uzs: f.cost === '' ? null : Math.round(Number(f.cost)),
      })
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={t('workForm.title')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label={t('common.date')}><input type="date" className="input" required max={todayStr()} value={f.date} onChange={set('date')} /></Row>
          <Row label={t('common.field')}>
            <select className="input" value={f.field_id} onChange={set('field_id')}>
              <option value="">{t('workForm.unspecified')}</option>
              {fields?.map((d) => <option key={d.id} value={d.id}>{d.name} · {tr('crop', d.crop)}</option>)}
            </select>
          </Row>
          <Row label={t('workForm.type')}>
            <select className="input" value={f.type} onChange={set('type')}>{TYPES.map((x) => <option key={x} value={x}>{tr('workType', x)}</option>)}</select>
          </Row>
          <Row label={t('workForm.cost')}><input type="number" inputMode="numeric" min="0" step="1" className="input" placeholder={t('common.optional')} value={f.cost} onChange={set('cost')} /></Row>
          <Row label={t('workForm.qty')}><input type="number" inputMode="decimal" min="0" step="any" className="input" placeholder={t('common.optional')} value={f.quantity} onChange={set('quantity')} /></Row>
          <Row label={t('workForm.unit')}>
            <select className="input" value={f.unit} onChange={set('unit')} disabled={f.quantity === ''}>{UNITS.map((u) => <option key={u} value={u}>{tr('unit', u)}</option>)}</select>
          </Row>
        </div>
        <Row label={t('workForm.what')}><input className="input" required maxLength={500} placeholder={t('workForm.placeholder')} value={f.description} onChange={set('description')} /></Row>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>{t('common.save')}</button>
      </form>
    </FormModal>
  )
}
