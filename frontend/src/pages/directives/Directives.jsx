import { useState } from 'react'
import { Check, ChevronDown, ChevronUp, ClipboardCheck, Download, Forward, Inbox, Megaphone, Paperclip, Play, Plus, Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { usePoll } from '../../hooks'
import { dateTime } from '../../format'
import FormModal, { Row } from '../../components/FormModal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import AudiencePicker from './AudiencePicker'

const PRIORITY_TONE = { normal: 'muted', important: 'warn', urgent: 'bad' }
const STATUS_TONE = { new: 'bad', read: 'warn', in_progress: 'primary', done: 'ok' }
const STEPS = ['new', 'read', 'in_progress', 'done']
const dueText = (d) => (d ? new Date(`${d}T00:00:00`).toLocaleDateString('ru-RU') : '')

/** Holat belgisi. */
const StatusPill = ({ status, overdue }) => {
  const { t } = useTranslation()
  return <Badge tone={overdue ? 'bad' : STATUS_TONE[status]}>{t(`dir.status.${status}`)}{overdue ? ` · ${t('dir.overdue')}` : ''}</Badge>
}

/** Bosqichlar chizig'i: Yangi -> O'qildi -> Bajarilmoqda -> Bajarildi. */
function Stepper({ status, kind }) {
  const { t } = useTranslation()
  const steps = kind === 'order' ? STEPS : STEPS.slice(0, 2)
  const at = steps.indexOf(status)
  return (
    <ol className="flex items-center gap-1 text-[11px]">
      {steps.map((s, i) => (
        <li key={s} className="flex items-center gap-1">
          <span className={`rounded-full px-2 py-0.5 font-semibold ${i <= at ? 'bg-primary text-white' : 'bg-ink/5 text-muted'}`}>{t(`dir.status.${s}`)}</span>
          {i < steps.length - 1 && <i className={`h-0.5 w-3 ${i < at ? 'bg-primary' : 'bg-ink/10'}`} />}
        </li>
      ))}
    </ol>
  )
}

/** Quyi bosqichlar yig'masi: "Tuman 1/2 · Fermer 0/5". */
function Downstream({ value }) {
  const { t } = useTranslation()
  const parts = Object.entries(value || {}).map(([k, v]) => `${t(`dir.target.${k}`)} ${v.done}/${v.total}`)
  return parts.length ? <span className="text-xs text-muted">{parts.join(' · ')}</span> : null
}

/** Sarlavha qatori (kiruvchi va chiquvchi kartalarda bir xil). */
function Title({ d, right }) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div className="min-w-0 space-y-1">
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge tone={d.kind === 'order' ? 'primary' : 'muted'}>{t(`dir.kind.${d.kind}`)}</Badge>
          <Badge tone={PRIORITY_TONE[d.priority]}>{t(`dir.priority.${d.priority}`)}</Badge>
        </div>
        <h3 className="text-base font-bold">{d.title}</h3>
        <p className="text-xs text-muted">{d.sender_name} · {dateTime(d.created_at)}{d.due_date && <> · <span className="font-semibold">{t('dir.due')}: {dueText(d.due_date)}</span></>}</p>
      </div>
      {right}
    </div>
  )
}

/** Matn, izoh va ilova fayl. */
function Body({ d }) {
  const { t } = useTranslation()
  const [err, setErr] = useState('')
  return (
    <div className="space-y-2 text-sm">
      {d.body && <p className="whitespace-pre-line">{d.body}</p>}
      {d.comment && <p className="rounded-xl bg-primary-light/70 px-3 py-2 text-xs dark:bg-primary/10">💬 {d.comment}</p>}
      {d.attachment_name && (
        <button className="btn-ghost !px-3 !py-1.5 !text-xs" onClick={() => api.download(`/api/directives/${d.id}/attachment`, d.attachment_name).catch((e) => setErr(e.message))}>
          <Paperclip size={14} />{d.attachment_name}<Download size={14} /></button>
      )}
      <ErrorNote text={err} />
      <span className="sr-only">{t('dir.attachment')}</span>
    </div>
  )
}

/** Kiruvchi karta: ochilganda "o'qildi" bo'ladi; Bajarilmoqda / Bajarildi (izoh bilan) / Pastga uzatish. */
function InboxCard({ row, role, reload, onForward }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const [done, setDone] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const d = row.directive
  const act = async (status, text) => {
    setError(''); setBusy(true)
    try { await api.post(`/api/directives/recipients/${row.recipient_id}/status`, { status, note: text }, { quiet: status === 'read' }); setDone(false); reload() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const toggle = () => { setOpen(!open); if (!open && row.status === 'new') act('read') }
  return (
    <li className={`card space-y-3 ${row.status === 'new' ? 'ring-2 ring-accent/60' : ''} ${row.overdue ? 'ring-2 ring-bad/50' : ''}`}>
      <Title d={d} right={<div className="flex items-center gap-2"><StatusPill status={row.status} overdue={row.overdue} />
        <button className="rounded-lg p-1 text-muted hover:bg-ink/5" onClick={toggle} aria-expanded={open} aria-label={d.title}>{open ? <ChevronUp size={18} /> : <ChevronDown size={18} />}</button></div>} />
      <Stepper status={row.status} kind={d.kind} />
      {row.forwarded && <p className="text-xs text-muted">{t('dir.forwardedTo', { to: t(`dir.target.${role === 'REGION' ? 'district' : 'farmer'}`) })} <Downstream value={row.downstream} /></p>}
      {open && (
        <div className="space-y-3 border-t border-ink/5 pt-3">
          <Body d={d} />
          {row.report_note && <p className="rounded-xl bg-ok/10 px-3 py-2 text-xs"><b>{t('dir.report')}:</b> {row.report_note}</p>}
          {row.status !== 'done' && (
            <div className="flex flex-wrap gap-2">
              {d.kind === 'order' && row.status !== 'in_progress' && <button className="btn-ghost !px-3 !py-2 !text-xs" disabled={busy} onClick={() => act('in_progress')}><Play size={14} />{t('dir.act.start')}</button>}
              {d.kind === 'order' && <button className="btn-primary !px-3 !py-2 !text-xs" disabled={busy} onClick={() => setDone(!done)}><Check size={14} />{t('dir.act.done')}</button>}
              {!row.forwarded && <button className="btn-accent !px-3 !py-2 !text-xs" onClick={() => onForward(row)}><Forward size={14} />{t(role === 'REGION' ? 'dir.act.toDistricts' : 'dir.act.toFarmers')}</button>}
            </div>
          )}
          {done && (
            <div className="space-y-2">
              <textarea className="input min-h-20" value={note} onChange={(e) => setNote(e.target.value)} placeholder={t('dir.reportPlaceholder')} maxLength={1000} />
              <button className="btn-primary !px-3 !py-2 !text-xs" disabled={busy || !note.trim()} onClick={() => act('done', note)}><ClipboardCheck size={14} />{t('dir.act.sendReport')}</button>
            </div>
          )}
          <ErrorNote text={error} />
        </div>
      )}
    </li>
  )
}

/** Chiquvchi karta: umumiy progress (muddati o'tganlar qizil) va har bir qabul qiluvchi holati. */
function OutboxCard({ row }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  return (
    <li className="card space-y-3">
      <Title d={row} right={<button className="rounded-lg p-1 text-muted hover:bg-ink/5" onClick={() => setOpen(!open)} aria-expanded={open} aria-label={row.title}>{open ? <ChevronUp size={18} /> : <ChevronDown size={18} />}</button>} />
      <div className="space-y-1">
        <div className="flex justify-between text-xs"><span>{t('dir.progress', { done: row.done, total: row.total })}</span>
          {row.overdue > 0 && <span className="font-semibold text-bad">{t('dir.overdueN', { n: row.overdue })}</span>}</div>
        <div className="flex h-2.5 overflow-hidden rounded-full bg-ink/10">
          <i className="h-full bg-ok transition-[width] duration-500" style={{ width: `${row.pct}%` }} />
          <i className="h-full bg-bad/70" style={{ width: `${row.total ? (row.overdue / row.total) * 100 : 0}%` }} />
        </div>
      </div>
      {open && (
        <div className="space-y-3 border-t border-ink/5 pt-3">
          <Body d={row} />
          <ul className="divide-y divide-ink/5 text-sm">
            {row.recipients.map((r) => (
              <li key={r.id} className="space-y-1 py-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className={`font-semibold ${r.overdue ? 'text-bad' : ''}`}>{r.name}</span>
                  <span className="flex items-center gap-1.5">{r.delivery === 'no_telegram' && <Badge tone="warn">{t('dir.noTg')}</Badge>}{r.delivery === 'failed' && <Badge tone="bad">{t('dir.failed')}</Badge>}<StatusPill status={r.status} overdue={r.overdue} /></span>
                </div>
                <Downstream value={r.downstream} />
                {r.report_note && <p className="text-xs text-muted">“{r.report_note}”</p>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </li>
  )
}

/** Yangi buyruq/e'lon yoki pastga uzatish oynasi. forward: kiruvchi qator (uzatish rejimi). */
function Composer({ role, forward, onClose, onDone }) {
  const { t } = useTranslation()
  const [kind, setKind] = useState('order')
  const [priority, setPriority] = useState('normal')
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [due, setDue] = useState(forward?.directive.due_date || '')
  const [comment, setComment] = useState('')
  const [file, setFile] = useState(null)
  const [picked, setPicked] = useState([])
  const [aud, setAud] = useState({ target: null, preview: null })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const opts = usePoll(role === 'DISTRICT' ? null : '/api/directives/options', 600000).data
  const targets = opts?.targets || []
  const farmerMode = role === 'DISTRICT'
  const maxDue = forward?.directive.due_date || undefined
  const isOrder = (forward ? forward.directive.kind : kind) === 'order'
  const count = farmerMode ? aud.preview?.total || 0 : picked.length
  const toggle = (id) => setPicked((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]))

  const submit = async (e) => {
    e.preventDefault()
    setError(''); setBusy(true)
    try {
      let res
      if (forward) {
        res = await api.post(`/api/directives/recipients/${forward.recipient_id}/forward`,
          { targets: picked, audience: farmerMode ? aud.target : null, comment, due_date: due || null }, { ok: 'toast.sent' })
      } else {
        const f = new FormData()
        f.append('kind', kind); f.append('priority', priority); f.append('title', title); f.append('body', body)
        if (due) f.append('due_date', due)
        f.append('targets', JSON.stringify(picked))
        if (farmerMode) f.append('audience', JSON.stringify(aud.target))
        if (file) f.append('file', file)
        res = await api.post('/api/directives', f, { ok: 'toast.sent' })
      }
      onDone(res)
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  const Chips = ({ items, value, onPick, k }) => (
    <div role="radiogroup" className="flex flex-wrap gap-2">
      {items.map((v) => <button type="button" key={v} role="radio" aria-checked={value === v} onClick={() => onPick(v)}
        className={`rounded-full border px-3 py-1.5 text-sm font-semibold transition ${value === v ? 'border-primary bg-primary-light text-brand' : 'border-ink/10 text-muted hover:text-text'}`}>{t(`dir.${k}.${v}`)}</button>)}
    </div>
  )
  return (
    <FormModal title={forward ? t('dir.forwardTitle') : t('dir.newTitle')} onClose={onClose} wide>
      <form onSubmit={submit} className="space-y-4">
        {forward ? <p className="rounded-xl bg-primary-light p-3 text-sm font-semibold">{forward.directive.title}</p> : (
          <>
            <div className="grid gap-4 sm:grid-cols-2">
              <div><span className="label">{t('dir.type')}</span><Chips items={['order', 'announcement']} value={kind} onPick={setKind} k="kind" /></div>
              <div><span className="label">{t('dir.importance')}</span><Chips items={['normal', 'important', 'urgent']} value={priority} onPick={setPriority} k="priority" /></div>
            </div>
            <Row label={t('dir.titleLabel')}><input className="input" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} required minLength={3} /></Row>
            <Row label={t('dir.bodyLabel')}><textarea className="input min-h-24" value={body} onChange={(e) => setBody(e.target.value)} maxLength={4000} /></Row>
          </>
        )}
        {forward && <Row label={t('dir.commentLabel')}><textarea className="input min-h-20" value={comment} onChange={(e) => setComment(e.target.value)} maxLength={1000} placeholder={t('dir.commentPlaceholder')} /></Row>}
        {isOrder && <Row label={t('dir.dueLabel')}><input className="input" type="date" value={due} max={maxDue} onChange={(e) => setDue(e.target.value)} required={!forward} /></Row>}
        {!forward && <Row label={t('dir.fileLabel')}><input className="input" type="file" onChange={(e) => setFile(e.target.files[0] || null)} accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.xls,.xlsx,.txt" /></Row>}
        {farmerMode ? <AudiencePicker onChange={(target, preview) => setAud({ target, preview })} /> : (
          <div>
            <div className="flex items-center justify-between"><span className="label !mb-0">{t(`dir.toWhom.${opts?.target_type || 'region'}`)}</span>
              <button type="button" className="text-xs font-semibold text-brand underline" onClick={() => setPicked(picked.length === targets.length ? [] : targets.map((x) => x.id))}>{picked.length === targets.length ? t('dir.clearAll') : t('dir.selectAll')}</button></div>
            {!opts ? <Skeleton className="mt-2 h-24" /> : (
              <ul className="mt-2 grid max-h-52 gap-x-4 overflow-y-auto rounded-xl border border-ink/10 p-2 text-sm sm:grid-cols-2">
                {targets.map((x) => (
                  <li key={x.id}><label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-ink/5">
                    <input type="checkbox" className="h-4 w-4 accent-primary" checked={picked.includes(x.id)} onChange={() => toggle(x.id)} />{x.name}</label></li>
                ))}
              </ul>
            )}
          </div>
        )}
        <ErrorNote text={error} />
        <button className="btn-primary w-full" disabled={busy || count === 0 || (!forward && title.trim().length < 3) || (isOrder && !forward && !due)}>
          <Send size={16} />{t('dir.send', { n: count })}
        </button>
      </form>
    </FormModal>
  )
}

/** "Buyruq va e'lonlar": Kiruvchi / Chiquvchi tablar, yangi yuborish va pastga uzatish. REPUBLIC, REGION va DISTRICT uchun. */
export default function Directives() {
  const { t } = useTranslation()
  const { auth } = useAuth()
  const role = auth.role
  const hasInbox = role !== 'REPUBLIC'
  const [tab, setTab] = useState(hasInbox ? 'in' : 'out')
  const [compose, setCompose] = useState(null) // null | {} (yangi) | {forward: qator}
  const inbox = usePoll(hasInbox ? '/api/directives/inbox' : null)
  const outbox = usePoll('/api/directives/outbox')
  const cur = tab === 'in' ? inbox : outbox
  const newCount = inbox.data?.filter((r) => r.status === 'new').length || 0
  const done = () => { setCompose(null); inbox.reload(); outbox.reload(); setTab('out') }
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-2xl"><Megaphone className="text-brand" />{t('dir.title')}</h1>
        <button className="btn-accent" onClick={() => setCompose({})}><Plus size={16} />{t('dir.new')}</button>
      </div>
      <div className="inline-grid grid-flow-col gap-1 rounded-xl bg-primary-light p-1 text-sm font-semibold dark:bg-primary/10" role="tablist">
        {hasInbox && <button role="tab" aria-selected={tab === 'in'} onClick={() => setTab('in')} className={`flex items-center gap-1.5 rounded-lg px-4 py-2 ${tab === 'in' ? 'bg-surface shadow-sm' : 'text-muted'}`}><Inbox size={15} />{t('dir.inbox')}{newCount > 0 && <span className="rounded-full bg-bad px-1.5 text-[11px] leading-5 text-white">{newCount}</span>}</button>}
        <button role="tab" aria-selected={tab === 'out'} onClick={() => setTab('out')} className={`flex items-center gap-1.5 rounded-lg px-4 py-2 ${tab === 'out' ? 'bg-surface shadow-sm' : 'text-muted'}`}><Send size={15} />{t('dir.outbox')}</button>
      </div>
      <ErrorNote text={cur.error} />
      {!cur.data ? <Skeleton className="h-40" /> : cur.data.length === 0 ? <Empty icon={tab === 'in' ? Inbox : Megaphone} text={t(tab === 'in' ? 'dir.emptyIn' : 'dir.emptyOut')} /> : (
        <ul className="space-y-4">
          {tab === 'in'
            ? cur.data.map((r) => <InboxCard key={r.recipient_id} row={r} role={role} reload={() => { inbox.reload(); outbox.reload() }} onForward={(row) => setCompose({ forward: row })} />)
            : cur.data.map((r) => <OutboxCard key={r.id} row={r} />)}
        </ul>
      )}
      {compose && <Composer role={role} forward={compose.forward} onClose={() => setCompose(null)} onDone={done} />}
    </div>
  )
}
