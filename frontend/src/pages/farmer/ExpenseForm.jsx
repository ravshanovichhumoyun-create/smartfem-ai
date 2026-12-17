import { useState } from 'react'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import FormModal, { Row, todayStr } from '../../components/FormModal'
import { ErrorNote } from '../../components/ui'

export const CATEGORIES = ["o'g'it", 'dori', "urug'", "yoqilg'i", 'texnika', 'ish haqi', 'boshqa']

/** "+ Xarajat qo'shish" formasi: /api/activities orqali saqlanadi (ish + moliya yozuvi). */
export default function ExpenseForm({ id, onClose, onSaved }) {
  const { data: fields } = usePoll(`/api/farmers/${id}/fields`, 60000)
  const [f, setF] = useState({ date: todayStr(), field_id: '', category: CATEGORIES[0], amount: '', note: '' })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    const amount = Math.round(Number(f.amount))
    if (!(amount > 0)) return setErr("Summani kiriting (0 dan katta).")
    setErr(''); setBusy(true)
    try {
      await api.post('/api/activities', {
        type: 'boshqa', category: f.category, cost_uzs: amount, date: f.date,
        field_id: f.field_id ? Number(f.field_id) : null,
        description: f.note.trim() || `${f.category[0].toUpperCase()}${f.category.slice(1)} xarajati`,
      })
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title="Xarajat qo'shish" onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label="Sana"><input type="date" className="input" required max={todayStr()} value={f.date} onChange={set('date')} /></Row>
          <Row label="Dala">
            <select className="input" value={f.field_id} onChange={set('field_id')}>
              <option value="">Umumiy</option>
              {fields?.map((d) => <option key={d.id} value={d.id}>{d.name} · {d.crop}</option>)}
            </select>
          </Row>
          <Row label="Kategoriya">
            <select className="input" value={f.category} onChange={set('category')}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select>
          </Row>
          <Row label="Summa, so'm"><input type="number" inputMode="numeric" min="1" step="1" required className="input" placeholder="150000" value={f.amount} onChange={set('amount')} /></Row>
        </div>
        <Row label="Izoh"><input className="input" maxLength={300} placeholder="Ixtiyoriy" value={f.note} onChange={set('note')} /></Row>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>Saqlash</button>
      </form>
    </FormModal>
  )
}
