import { useState } from 'react'
import { ClipboardList, Globe, Mic, Plus, Type } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { Skeleton, Empty, ErrorNote, Badge } from '../../components/ui'
import { dateTime, money } from '../../format'
import WorkForm from './WorkForm'

const SOURCE = { voice: Mic, text: Type, web: Globe }

/** Oxirgi ishlar (botdan kelganlari ham o'zi paydo bo'ladi). */
export default function Works({ id }) {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll(`/api/farmers/${id}/activities?limit=30`)
  const [adding, setAdding] = useState(false)
  return (
    <div className="card">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg">{t('works.title')}</h2>
        <button className="btn-primary" onClick={() => setAdding(true)}><Plus size={16} />{t('works.add')}</button>
      </div>
      {adding && <WorkForm id={id} onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload() }} />}
      <ErrorNote text={error} />
      {!data ? <Skeleton className="mt-4 h-40" /> : data.length === 0 ? (
        <Empty icon={ClipboardList} text={t('works.empty')} action={{ label: t('works.add'), icon: Plus, onClick: () => setAdding(true) }} />
      ) : (
        <ul className="mt-4 divide-y divide-ink/5">
          {data.map((a) => {
            const Icon = SOURCE[a.source] || Globe
            return (
              <li key={a.id} className="flex items-start gap-3 py-3 text-sm">
                <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-primary-light text-brand" title={tr('source', a.source)}><Icon size={16} /></span>
                <div className="min-w-0 flex-1">
                  <p className="font-semibold">{tr('workType', a.type)}{a.field_name ? ` · ${a.field_name}` : ''}</p>
                  <p className="break-words text-muted">{a.description}</p>
                  <p className="mt-1 text-xs text-muted">{dateTime(a.created_at)}</p>
                </div>
                <div className="space-y-1 text-right">
                  {a.quantity != null && <Badge>{a.quantity} {tr('unit', a.unit)}</Badge>}
                  {a.cost_uzs ? <p className="text-xs text-muted">{money(a.cost_uzs)}</p> : null}
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
