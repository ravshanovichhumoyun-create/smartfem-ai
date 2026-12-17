import { useState } from 'react'
import { Banknote, Pencil, Phone, Plus, UserMinus, UserPlus, Users, Wallet } from 'lucide-react'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import FormModal, { Row, todayStr } from '../../components/FormModal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { money, monthLong } from '../../format'

const POSITIONS = ['traktorchi', 'ishchi', 'qorovul', 'haydovchi', 'agronom', 'sug\'orishchi']

/** Xodimlar: ro'yxat, qo'shish/tahrirlash, faol emas qilish, oylik to'lash. FAQAT fermerga ko'rinadi (Data Firewall). */
export default function Workers({ id }) {
  const base = `/api/farmers/${id}/workers`
  const { data, error, reload } = usePoll(base)
  const [modal, setModal] = useState(null) // { kind: 'edit'|'pay'|'off', worker? }
  const [err, setErr] = useState('')
  const close = () => setModal(null)
  const saved = () => { close(); reload() }
  const s = data?.summary

  const cards = s && [
    ['Xodimlar', s.count, false], ['Oylik fond', s.payroll_uzs, true],
    ["Shu oyda to'langan", s.paid_uzs, true], ["To'lanmagan qoldi", s.unpaid_uzs, true],
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg">Xodimlar</h2>
        <button className="btn-primary" onClick={() => setModal({ kind: 'edit' })}><Plus size={16} />Xodim qo'shish</button>
      </div>
      <ErrorNote text={err || error} />

      {!data ? <Skeleton className="h-28" /> : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {cards.map(([label, v, isMoney]) => (
            <Reveal key={label} inView={false} className="card !p-5">
              <p className="text-sm text-muted">{label}</p>
              <p className="mt-1 text-base font-bold sm:text-xl">{isMoney ? money(v) : v}</p>
            </Reveal>
          ))}
        </div>
      )}

      {!data ? <Skeleton className="h-60" /> : data.workers.length === 0 ? (
        <div className="card"><Empty icon={Users} text="Hali xodimlar yo'q. Birinchisini qo'shing." /></div>
      ) : (
        <ul className="space-y-4">
          {data.workers.map((w) => (
            <li key={w.id} className={`card ${w.is_active ? '' : 'opacity-60'}`}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="flex flex-wrap items-center gap-2 font-semibold">{w.full_name}
                    <Badge tone="primary">{w.position}</Badge>
                    {!w.is_active ? <Badge>Faol emas</Badge> : w.paid_this_month ? <Badge tone="ok">To'langan</Badge> : <Badge tone="warn">To'lanmagan</Badge>}
                  </p>
                  <p className="mt-1 flex flex-wrap items-center gap-x-4 text-sm text-muted">
                    {w.phone && <span className="inline-flex items-center gap-1"><Phone size={13} />{w.phone}</span>}
                    <span>Ishga kirgan: {w.hired_at}</span>
                  </p>
                </div>
                <p className="text-lg font-bold">{money(w.monthly_salary_uzs)}<span className="text-xs font-normal text-muted"> / oy</span></p>
              </div>

              {w.payments.length > 0 && (
                <p className="mt-3 text-xs text-muted">
                  To'lovlar: {w.payments.map((p) => `${monthLong(p.month)} (${money(p.amount_uzs)})`).join(' · ')}
                </p>
              )}

              <div className="mt-4 flex flex-wrap gap-2">
                {w.is_active ? (
                  <>
                    {!w.paid_this_month && <button className="btn-primary" onClick={() => setModal({ kind: 'pay', worker: w })}><Banknote size={16} />Oylik to'lash</button>}
                    <button className="btn-ghost" onClick={() => setModal({ kind: 'edit', worker: w })}><Pencil size={16} />Tahrirlash</button>
                    <button className="btn-ghost text-bad" onClick={() => setModal({ kind: 'off', worker: w })}><UserMinus size={16} />Faol emas</button>
                  </>
                ) : (
                  <button className="btn-ghost" onClick={async () => { setErr(''); try { await api.patch(`${base}/${w.id}`, { is_active: true }); reload() } catch (e) { setErr(e.message) } }}><UserPlus size={16} />Qayta faollashtirish</button>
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
  const [f, setF] = useState({
    full_name: worker?.full_name || '', phone: worker?.phone || '', position: worker?.position || POSITIONS[0],
    monthly_salary_uzs: worker?.monthly_salary_uzs ?? '', hired_at: worker?.hired_at || todayStr(),
  })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    const body = { ...f, phone: f.phone.trim() || null, monthly_salary_uzs: Math.round(Number(f.monthly_salary_uzs)) }
    try {
      if (worker) await api.patch(`${base}/${worker.id}`, body)
      else await api.post(base, body)
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={worker ? 'Xodimni tahrirlash' : "Xodim qo'shish"} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Row label="Ism-familiya"><input className="input" required minLength={2} maxLength={150} value={f.full_name} onChange={set('full_name')} /></Row>
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label="Telefon"><input type="tel" className="input" placeholder="+998 90 123 45 67" maxLength={30} value={f.phone} onChange={set('phone')} /></Row>
          <Row label="Lavozim">
            <input className="input" list="positions" required minLength={2} maxLength={50} value={f.position} onChange={set('position')} />
            <datalist id="positions">{POSITIONS.map((p) => <option key={p} value={p} />)}</datalist>
          </Row>
          <Row label="Oylik maosh, so'm"><input type="number" inputMode="numeric" min="0" step="1" required className="input" value={f.monthly_salary_uzs} onChange={set('monthly_salary_uzs')} /></Row>
          <Row label="Ishga kirgan sana"><input type="date" className="input" required max={todayStr()} value={f.hired_at} onChange={set('hired_at')} /></Row>
        </div>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>Saqlash</button>
      </form>
    </FormModal>
  )
}

/** Oylik to'lash: summa o'zgartirilishi mumkin; moliyaga "ish haqi" bo'lib yoziladi. */
function PayForm({ base, worker, month, onClose, onSaved }) {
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
    <FormModal title="Oylik to'lash" onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <p className="text-sm text-muted">{worker.full_name} · {worker.position} · {monthLong(month)}</p>
        <Row label="Summa, so'm"><input type="number" inputMode="numeric" min="1" step="1" required className="input" value={amount} onChange={(e) => setAmount(e.target.value)} /></Row>
        <p className="flex items-center gap-2 text-xs text-muted"><Wallet size={14} />Xarajatlaringizga "ish haqi" bo'lib yoziladi.</p>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>To'lash</button>
      </form>
    </FormModal>
  )
}

/** Xodimni faol emas qilishni tasdiqlash (to'lov tarixi saqlanadi). */
function ConfirmOff({ base, worker, onClose, onSaved }) {
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  async function off() {
    setErr(''); setBusy(true)
    try { await api.del(`${base}/${worker.id}`); onSaved() } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <FormModal title="Faol emas qilinsinmi?" onClose={onClose}>
      <p className="text-sm text-muted">{worker.full_name} oylik fondidan chiqadi. To'lov tarixi saqlanadi, istasangiz qayta faollashtirasiz.</p>
      <div className="mt-4"><ErrorNote text={err} /></div>
      <div className="mt-5 flex gap-3">
        <button className="btn-ghost flex-1" onClick={onClose}>Bekor</button>
        <button className="btn-primary flex-1" disabled={busy} onClick={off}>Ha, faol emas</button>
      </div>
    </FormModal>
  )
}
