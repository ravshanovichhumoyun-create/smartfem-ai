import { useState } from 'react'
import { Check, Droplets, Pencil, TriangleAlert, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { money } from '../../format'
import { tr } from '../../i18n'
import { ErrorNote } from '../ui'

const TYPES = ["sug'orish", "o'g'itlash", 'dorilash', 'kultivatsiya', "o'toq qilish", 'ekish', "hosil yig'ish", 'boshqa']
const UNITS = ['kg', 'litr', 'm³', 'ga', 'soat', 'kishi-kun', 'dona']
const CATEGORIES = ["o'g'it", 'dori', "urug'", "yoqilg'i", 'texnika', 'ish haqi', 'boshqa']

function Line({ label, children }) {
  return <div className="flex justify-between gap-3 py-1"><dt className="text-muted">{label}</dt><dd className="text-right font-semibold">{children}</dd></div>
}

/** Karta tagidagi holat: saqlandi / bekor qilindi. */
function Done({ state }) {
  const { t } = useTranslation()
  return state === 'saved'
    ? <p className="mt-3 flex items-center gap-1.5 text-sm font-semibold text-ok"><Check size={16} />{t('assistant.saved')}</p>
    : <p className="mt-3 flex items-center gap-1.5 text-sm text-muted"><X size={16} />{t('assistant.cancelled')}</p>
}

/** "Saqlash / Tahrirlash / Bekor" tugmalari va umumiy holat boshqaruvi. save() muvaffaqiyatli bo'lsa karta "saqlandi" bo'ladi. */
function Actions({ card, msgId, edit, setEdit, save, canSave, onState }) {
  const { t } = useTranslation()
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const finish = async (state) => { await api.patch(`/api/ai/assistant/messages/${msgId}`, { state }, { quiet: true }); onState(state) }
  const doSave = async () => {
    setErr(''); setBusy(true)
    try { await save(); await finish('saved') } catch (e) { setErr(e.message); setBusy(false) }
  }
  if (card.state !== 'pending') return <Done state={card.state} />
  return (
    <div className="mt-3 space-y-2">
      <ErrorNote text={err} />
      {card.confidence != null && card.confidence < 0.75 && (
        <p className="flex items-start gap-2 text-xs text-warn"><TriangleAlert size={14} className="mt-0.5 shrink-0" />{t('assistant.lowConfidence')}</p>
      )}
      <div className="flex flex-wrap gap-2">
        <button onClick={doSave} disabled={busy || !canSave} className="btn-primary !px-4 !py-2"><Check size={15} />{t('common.save')}</button>
        <button onClick={() => setEdit(!edit)} disabled={busy} className="btn-ghost !px-4 !py-2"><Pencil size={15} />{t('assistant.edit')}</button>
        <button onClick={() => finish('cancelled').catch((e) => setErr(e.message))} disabled={busy} className="btn-ghost !px-4 !py-2 !text-muted">{t('common.cancel')}</button>
      </div>
    </div>
  )
}

/** Ish yozish kartasi. Saqlash -> POST /api/activities. */
export function ActivityCard({ msg, fields, onState }) {
  const { t } = useTranslation()
  const [edit, setEdit] = useState(false)
  const [c, setC] = useState(msg.card)
  const set = (k) => (e) => setC({ ...c, [k]: e.target.value })
  const qty = c.quantity === '' || c.quantity == null ? null : Number(c.quantity)
  const save = () => api.post('/api/activities', {
    type: c.type, description: c.description, field_id: c.field_id ? Number(c.field_id) : null, quantity: qty,
    unit: qty == null ? null : c.unit || 'kg', cost_uzs: c.cost_uzs ? Math.round(Number(c.cost_uzs)) : null,
    raw_text: c.raw_text || null, source: 'web',
  })
  return (
    <div className="text-sm">
      <p className="mb-2 font-bold">{t('assistant.workCard')}</p>
      {edit && c.state === 'pending' ? (
        <div className="space-y-2">
          <select className="input" value={c.type} onChange={set('type')}>{TYPES.map((x) => <option key={x} value={x}>{tr('workType', x)}</option>)}</select>
          <input className="input" value={c.description} onChange={set('description')} maxLength={500} placeholder={t('assistant.description')} />
          <select className="input" value={c.field_id ?? ''} onChange={set('field_id')}>
            <option value="">{t('assistant.noField')}</option>{fields.map((f) => <option key={f.id} value={f.id}>{f.name} · {tr('crop', f.crop)}</option>)}
          </select>
          <div className="grid grid-cols-2 gap-2">
            <input type="number" min="0" className="input" value={c.quantity ?? ''} onChange={set('quantity')} placeholder={t('assistant.quantity')} />
            <select className="input" value={c.unit || 'kg'} onChange={set('unit')}>{UNITS.map((u) => <option key={u} value={u}>{tr('unit', u)}</option>)}</select>
          </div>
          <input type="number" min="0" className="input" value={c.cost_uzs ?? ''} onChange={set('cost_uzs')} placeholder={t('assistant.cost')} />
        </div>
      ) : (
        <dl className="divide-y divide-ink/5">
          <Line label={t('assistant.type')}>{tr('workType', c.type)}</Line>
          <Line label={t('assistant.field')}>{fields.find((f) => String(f.id) === String(c.field_id))?.name || c.field_name || '—'}</Line>
          <Line label={t('assistant.description')}>{c.description}</Line>
          {qty != null && <Line label={t('assistant.quantity')}>{qty} {tr('unit', c.unit)}</Line>}
          {c.cost_uzs > 0 && <Line label={t('assistant.cost')}>{money(c.cost_uzs)}</Line>}
        </dl>
      )}
      <Actions card={c} msgId={msg.id} edit={edit} setEdit={setEdit} save={save} canSave={!!c.description} onState={(s) => onState(msg.id, { ...c, state: s })} />
    </div>
  )
}

/** Xarajat kartasi. Saqlash -> POST /api/farmers/me/expenses. */
export function ExpenseCard({ msg, fields, onState }) {
  const { t } = useTranslation()
  const [edit, setEdit] = useState(!msg.card.amount_uzs)
  const [c, setC] = useState(msg.card)
  const set = (k) => (e) => setC({ ...c, [k]: e.target.value })
  const amount = Math.round(Number(c.amount_uzs))
  const fieldName = fields.find((f) => String(f.id) === String(c.field_id))?.name || c.field_name
  const save = () => api.post('/api/farmers/me/expenses', {
    category: c.category, amount_uzs: amount, note: [c.note, fieldName].filter(Boolean).join(' · ') || null })
  return (
    <div className="text-sm">
      <p className="mb-2 font-bold">{t('assistant.expenseCard')}</p>
      {edit && c.state === 'pending' ? (
        <div className="space-y-2">
          <input type="number" min="1" className="input" value={c.amount_uzs ?? ''} onChange={set('amount_uzs')} placeholder={t('expenseForm.amount')} />
          <select className="input" value={c.category} onChange={set('category')}>{CATEGORIES.map((x) => <option key={x} value={x}>{tr('category', x)}</option>)}</select>
          <select className="input" value={c.field_id ?? ''} onChange={set('field_id')}>
            <option value="">{t('assistant.noField')}</option>{fields.map((f) => <option key={f.id} value={f.id}>{f.name} · {tr('crop', f.crop)}</option>)}
          </select>
          <input className="input" value={c.note || ''} onChange={set('note')} maxLength={250} placeholder={t('expenseForm.note')} />
        </div>
      ) : (
        <dl className="divide-y divide-ink/5">
          <Line label={t('expenseForm.amount')}>{amount > 0 ? money(amount) : '—'}</Line>
          <Line label={t('expenseForm.category')}>{tr('category', c.category)}</Line>
          <Line label={t('assistant.field')}>{fieldName || '—'}</Line>
          {c.note && <Line label={t('expenseForm.note')}>{c.note}</Line>}
        </dl>
      )}
      <Actions card={c} msgId={msg.id} edit={edit} setEdit={setEdit} save={save} canSave={amount > 0} onState={(s) => onState(msg.id, { ...c, state: s })} />
    </div>
  )
}

/** Sug'orish javobi: matn + 7 kunlik kichik jadval (qaysi kun sug'orish). */
export function IrrigationCard({ msg }) {
  const days = msg.card?.days || []
  return (
    <div className="text-sm">
      <p>{msg.text}</p>
      {days.length > 0 && (
        <ul className="mt-3 grid grid-cols-7 gap-1 text-center text-[11px]">
          {days.map((d) => (
            <li key={d.date} className={`rounded-lg px-0.5 py-1.5 ${d.irrigate ? 'bg-primary-light font-semibold text-brand' : 'bg-ink/5 text-muted'}`}>
              <Droplets size={13} className="mx-auto mb-0.5" />{d.date.slice(8, 10)}.{d.date.slice(5, 7)}
              <br />{d.irrigate ? `${Math.round(d.m3)} m³` : '—'}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
