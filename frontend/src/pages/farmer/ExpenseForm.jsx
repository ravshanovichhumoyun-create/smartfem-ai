import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import FormModal, { Row, todayStr } from '../../components/FormModal'
import { ErrorNote } from '../../components/ui'

export const CATEGORIES = ["o'g'it", 'dori', "urug'", "yoqilg'i", 'texnika', 'ish haqi', 'boshqa']

/** "+ Xarajat qo'shish" formasi: faqat moliyaga yoziladi (POST /api/farmers/me/expenses), dala ishi yaratilmaydi. */
export default function ExpenseForm({ onClose, onSaved }) {
  const { t } = useTranslation()
  const [f, setF] = useState({ date: todayStr(), category: CATEGORIES[0], amount: '', note: '' })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    const amount = Math.round(Number(f.amount))
    if (!(amount > 0)) return setErr(t('expenseForm.amountError'))
    setErr(''); setBusy(true)
    try {
      await api.post('/api/farmers/me/expenses', { date: f.date, category: f.category, amount_uzs: amount, note: f.note.trim() || null })
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={t('expenseForm.title')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label={t('common.date')}><input type="date" className="input" required max={todayStr()} value={f.date} onChange={set('date')} /></Row>
          <Row label={t('expenseForm.category')}>
            <select className="input" value={f.category} onChange={set('category')}>{CATEGORIES.map((c) => <option key={c} value={c}>{tr('category', c)}</option>)}</select>
          </Row>
        </div>
        <Row label={t('expenseForm.amount')}><input type="number" inputMode="numeric" min="1" step="1" required className="input" placeholder="150000" value={f.amount} onChange={set('amount')} /></Row>
        <Row label={t('expenseForm.note')}><input className="input" maxLength={300} placeholder={t('common.optional')} value={f.note} onChange={set('note')} /></Row>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>{t('common.save')}</button>
      </form>
    </FormModal>
  )
}
