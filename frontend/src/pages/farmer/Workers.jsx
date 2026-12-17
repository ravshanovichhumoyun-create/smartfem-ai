import { useState } from 'react'
import { Banknote, Pencil, Phone, Plus, UserMinus, UserPlus, Users, Wallet } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import FormModal, { Row, todayStr } from '../../components/FormModal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { money, monthLong } from '../../format'

const POSITIONS = ['traktorchi', 'ishchi', 'qorovul', 'haydovchi', 'agronom', 'sug\'orishchi']

/** Xodimlar: ro'yxat, qo'shish/tahrirlash, faol emas qilish, oylik to'lash. FAQAT fermerga ko'rinadi (Data Firewall). */
export default function Workers({ id }) {
  const { t } = useTranslation()
  const base = `/api/farmers/${id}/workers`
  const { data, error, reload } = usePoll(base)
  const [modal, setModal] = useState(null) // { kind: 'edit'|'pay'|'off', worker? }
  const [err, setErr] = useState('')
  const close = () => setModal(null)
  const saved = () => { close(); reload() }
  const s = data?.summary

  const cards = s && [
    [t('staff.count'), s.count, false, 'card', 'text-brand'], [t('staff.payroll'), s.payroll_uzs, true, 'card-gold', 'text-gold'],
    [t('staff.paid'), s.paid_uzs, true, 'card-income', 'text-income'], [t('staff.unpaid'), s.unpaid_uzs, true, 'card-outgo', 'text-outgo'],
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg">{t('staff.title')}</h2>
        <button className="btn-primary" onClick={() => setModal({ kind: 'edit' })}><Plus size={16} />{t('staff.add')}</button>
      </div>
      <ErrorNote text={err || error} />

      {!data ? <Skeleton className="h-28" /> : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {cards.map(([label, v, isMoney, card, color], i) => (
            <Reveal key={label} inView={false} delay={i * 0.06} className={`card ${card} !p-5`}>
              <p className="text-sm font-semibold text-muted">{label}</p>
              <p className={`mt-1 text-lg font-extrabold sm:text-2xl ${color}`}>{isMoney ? money(v) : v}</p>
            </Reveal>
          ))}
        </div>
      )}

      {!data ? <Skeleton className="h-60" /> : data.workers.length === 0 ? (
        <div className="card"><Empty icon={Users} text={t('staff.empty')} action={{ label: t('staff.add'), icon: Plus, onClick: () => setModal({ kind: 'edit' }) }} /></div>
      ) : (
        <ul className="space-y-4">
          {data.workers.map((w) => (
            <li key={w.id} className={`card ${w.is_active ? '' : 'opacity-60'}`}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="flex flex-wrap items-center gap-2 font-semibold">{w.full_name}
                    <Badge tone="primary">{tr('position', w.position)}</Badge>
                    {!w.is_active ? <Badge>{t('staff.inactive')}</Badge> : w.paid_this_month ? <Badge tone="ok">{t('staff.paidBadge')}</Badge> : <Badge tone="warn">{t('staff.unpaidBadge')}</Badge>}
                  </p>
                  <p className="mt-1 flex flex-wrap items-center gap-x-4 text-sm text-muted">
                    {w.phone && <span className="inline-flex items-center gap-1"><Phone size={13} />{w.phone}</span>}
                    <span>{t('staff.hired', { date: w.hired_at })}</span>
                  </p>
                </div>
                <p className="text-lg font-bold">{money(w.monthly_salary_uzs)}<span className="text-xs font-normal text-muted"> {t('staff.perMonth')}</span></p>
              </div>

              {w.payments.length > 0 && (
                <p className="mt-3 text-xs text-muted">
                  {t('staff.payments')} {w.payments.map((p) => `${monthLong(p.month)} (${money(p.amount_uzs)})`).join(' · ')}
                </p>
              )}

              <div className="mt-4 flex flex-wrap gap-2">
                {w.is_active ? (
                  <>
                    {!w.paid_this_month && <button className="btn-primary" onClick={() => setModal({ kind: 'pay', worker: w })}><Banknote size={16} />{t('staff.pay')}</button>}
                    <button className="btn-ghost" onClick={() => setModal({ kind: 'edit', worker: w })}><Pencil size={16} />{t('staff.edit')}</button>
                    <button className="btn-ghost text-bad" onClick={() => setModal({ kind: 'off', worker: w })}><UserMinus size={16} />{t('staff.deactivate')}</button>
                  </>
                ) : (
                  <button className="btn-ghost" onClick={async () => { setErr(''); try { await api.patch(`${base}/${w.id}`, { is_active: true }); reload() } catch (e) { setErr(e.message) } }}><UserPlus size={16} />{t('staff.reactivate')}</button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}

      {modal?.kind === 'edit' && <WorkerForm base={base} worker={modal.worker} onClose={close} onSaved={saved} />}
      {modal?.kind === 'pay' && <PayForm base={base} worker={modal.worker} month={s.month} onClose={close} onSaved={saved} />}
      {modal?.kind === 'off' && <ConfirmOff base={base} worker={modal.worker} onClose={close} onSaved={saved} />}
    </div>
  )
}

/** Xodim qo'shish / tahrirlash. */
function WorkerForm({ base, worker, onClose, onSaved }) {
  const { t } = useTranslation()
  const [f, setF] = useState({
    full_name: worker?.full_name || '', phone: worker?.phone || '', position: tr('position', worker?.position || POSITIONS[0]),
    monthly_salary_uzs: worker?.monthly_salary_uzs ?? '', hired_at: worker?.hired_at || todayStr(),
  })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    // Ro'yxatdagi lavozim tanlansa, bazaga asl (kalit) nomi yoziladi; o'zi yozgan bo'lsa shundayligicha
    const position = POSITIONS.find((p) => tr('position', p) === f.position.trim()) || f.position.trim()
    const body = { ...f, position, phone: f.phone.trim() || null, monthly_salary_uzs: Math.round(Number(f.monthly_salary_uzs)) }
    try {
      if (worker) await api.patch(`${base}/${worker.id}`, body)
      else await api.post(base, body)
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={worker ? t('staff.editTitle') : t('staff.add')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Row label={t('staff.fullName')}><input className="input" required minLength={2} maxLength={150} value={f.full_name} onChange={set('full_name')} /></Row>
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label={t('staff.phone')}><input type="tel" className="input" placeholder="+998 90 123 45 67" maxLength={30} value={f.phone} onChange={set('phone')} /></Row>
          <Row label={t('staff.position')}>
            <input className="input" list="positions" required minLength={2} maxLength={50} value={f.position} onChange={set('position')} />
            <datalist id="positions">{POSITIONS.map((p) => <option key={p} value={tr('position', p)} />)}</datalist>
          </Row>
          <Row label={t('staff.salary')}><input type="number" inputMode="numeric" min="0" step="1" required className="input" value={f.monthly_salary_uzs} onChange={set('monthly_salary_uzs')} /></Row>
          <Row label={t('staff.hiredAt')}><input type="date" className="input" required max={todayStr()} value={f.hired_at} onChange={set('hired_at')} /></Row>
        </div>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>{t('common.save')}</button>
      </form>
    </FormModal>
  )
}

/** Oylik to'lash: summa o'zgartirilishi mumkin; moliyaga "ish haqi" bo'lib yoziladi. */
function PayForm({ base, worker, month, onClose, onSaved }) {
  const { t } = useTranslation()
  const [amount, setAmount] = useState(worker.monthly_salary_uzs)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    try { await api.post(`${base}/${worker.id}/pay`, { month, amount_uzs: Math.round(Number(amount)) }); onSaved() }
    catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={t('staff.payTitle')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <p className="text-sm text-muted">{worker.full_name} · {tr('position', worker.position)} · {monthLong(month)}</p>
        <Row label={t('staff.amount')}><input type="number" inputMode="numeric" min="1" step="1" required className="input" value={amount} onChange={(e) => setAmount(e.target.value)} /></Row>
        <p className="flex items-center gap-2 text-xs text-muted"><Wallet size={14} />{t('staff.payNote')}</p>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>{t('staff.payBtn')}</button>
      </form>
    </FormModal>
  )
}

/** Xodimni faol emas qilishni tasdiqlash (to'lov tarixi saqlanadi). */
function ConfirmOff({ base, worker, onClose, onSaved }) {
  const { t } = useTranslation()
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  async function off() {
    setErr(''); setBusy(true)
    try { await api.del(`${base}/${worker.id}`); onSaved() } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <FormModal title={t('staff.offTitle')} onClose={onClose}>
      <p className="text-sm text-muted">{t('staff.offText', { name: worker.full_name })}</p>
      <div className="mt-4"><ErrorNote text={err} /></div>
      <div className="mt-5 flex gap-3">
        <button className="btn-ghost flex-1" onClick={onClose}>{t('common.cancel')}</button>
        <button className="btn-primary flex-1" disabled={busy} onClick={off}>{t('staff.offYes')}</button>
      </div>
    </FormModal>
  )
}
