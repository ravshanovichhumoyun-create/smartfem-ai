import { Check, Megaphone, Play } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { dateTime } from '../../format'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

const TONE = { new: 'bad', read: 'warn', in_progress: 'primary', done: 'ok' }

/** Fermerga kelgan buyruq va e'lonlar (tuman yuborganlari). Holatni shu yerda yoki botdagi tugma bilan o'zgartirish mumkin. */
export default function FarmerDirectives({ id }) {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll(`/api/farmers/${id}/directives`)
  const set = (rid, status) => api.post(`/api/farmers/${id}/directives/${rid}/status`, { status }).then(reload).catch(() => {})
  return (
    <div className="space-y-6">
      <h1 className="flex items-center gap-2 text-2xl"><Megaphone className="text-brand" />{t('dir.farmerTitle')}</h1>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? <Empty icon={Megaphone} text={t('dir.farmerEmpty')} /> : (
        <ul className="space-y-4">
          {data.map((r) => (
            <li key={r.recipient_id} className={`card space-y-2 ${r.overdue ? 'ring-2 ring-bad/50' : ''}`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="flex gap-1.5"><Badge tone={r.directive.kind === 'order' ? 'primary' : 'muted'}>{t(`dir.kind.${r.directive.kind}`)}</Badge>
                  <Badge tone={r.directive.priority === 'urgent' ? 'bad' : r.directive.priority === 'important' ? 'warn' : 'muted'}>{t(`dir.priority.${r.directive.priority}`)}</Badge></span>
                <Badge tone={r.overdue ? 'bad' : TONE[r.status]}>{t(`dir.status.${r.status}`)}{r.overdue ? ` · ${t('dir.overdue')}` : ''}</Badge>
              </div>
              <h3 className="text-base font-bold">{r.directive.title}</h3>
              {r.directive.body && <p className="whitespace-pre-line text-sm">{r.directive.body}</p>}
              <p className="text-xs text-muted">{r.directive.sender_name} · {dateTime(r.directive.created_at)}{r.directive.due_date && ` · ${t('dir.due')}: ${new Date(`${r.directive.due_date}T00:00:00`).toLocaleDateString('ru-RU')}`}</p>
              {r.status !== 'done' && (
                <div className="flex gap-2 pt-1">
                  {r.directive.kind === 'announcement'
                    ? r.status === 'new' && <button className="btn-ghost !px-3 !py-2 !text-xs" onClick={() => set(r.recipient_id, 'read')}>{t('dir.act.read')}</button>
                    : <>
                      {r.status !== 'in_progress' && <button className="btn-ghost !px-3 !py-2 !text-xs" onClick={() => set(r.recipient_id, 'in_progress')}><Play size={14} />{t('dir.act.start')}</button>}
                      <button className="btn-primary !px-3 !py-2 !text-xs" onClick={() => set(r.recipient_id, 'done')}><Check size={14} />{t('dir.act.done')}</button>
                    </>}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
