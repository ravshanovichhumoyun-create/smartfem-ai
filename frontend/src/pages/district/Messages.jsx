import { useState } from 'react'
import { ChevronDown, Megaphone, MessageSquare } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime } from '../../format'

const STATUS = { sent: 'ok', failed: 'bad', no_telegram: 'muted' }

/** Xabarlar tarixi: kimga, qachon, nima, nechta fermerga yetdi. */
export default function Messages({ notify }) {
  const { t } = useTranslation()
  const { data, error } = usePoll('/api/district/broadcasts')
  const [open, setOpen] = useState(null)
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg">{t('dp.history')}</h2>
        <button className="btn-accent" onClick={() => notify({})}><Megaphone size={16} />{t('dp.newMessage')}</button>
      </div>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? <div className="card"><Empty icon={MessageSquare} text={t('dp.noMessages')} /></div> : data.map((b) => (
        <div key={b.id} className="card space-y-3 !p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
            <span className="flex flex-wrap items-center gap-2">
              <Badge tone="primary">{t(`dp.aud_${b.audience}`)}{b.detail ? `: ${tr(b.audience === 'crop' ? 'crop' : 'disease', b.detail)}` : ''}</Badge>
              {dateTime(b.created_at)} · {b.staff_name}
            </span>
            <Badge tone={b.sent === b.linked ? 'ok' : 'warn'}>{t('dp.delivered', { sent: b.sent, total: b.total })}</Badge>
          </div>
          <p className="whitespace-pre-wrap text-sm">{b.text}</p>
          <button className="inline-flex items-center gap-1 text-sm font-semibold text-brand" aria-expanded={open === b.id} onClick={() => setOpen(open === b.id ? null : b.id)}>
            {t('dp.recipients')}<ChevronDown size={14} className={open === b.id ? 'rotate-180' : ''} />
          </button>
          {open === b.id && <Recipients id={b.id} />}
        </div>
      ))}
    </div>
  )
}

/** Xabar oluvchilar ro'yxati (ochilganda yuklanadi). */
function Recipients({ id }) {
  const { t } = useTranslation()
  const { data, error } = usePoll(`/api/district/broadcasts/${id}`, 60000)
  if (error) return <ErrorNote text={error} />
  if (!data) return <Skeleton className="h-16" />
  return (
    <ul className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
      {data.recipients.map((r) => (
        <li key={r.farmer_id} className="flex items-center justify-between gap-2 py-1"><span className="truncate">{r.full_name}</span><Badge tone={STATUS[r.status]}>{t(`dp.rs_${r.status}`)}</Badge></li>
      ))}
    </ul>
  )
}
