import { useState } from 'react'
import { ClipboardList, Globe, Mic, Plus, Type } from 'lucide-react'
import { usePoll } from '../../hooks'
import { Skeleton, Empty, ErrorNote, Badge } from '../../components/ui'
import { dateTime, money } from '../../format'
import WorkForm from './WorkForm'

const SOURCE = { voice: [Mic, 'Ovoz'], text: [Type, 'Matn'], web: [Globe, 'Sayt'] }

/** Oxirgi ishlar (botdan kelganlari ham o'zi paydo bo'ladi). */
export default function Works({ id }) {
  const { data, error, reload } = usePoll(`/api/farmers/${id}/activities?limit=30`)
  const [adding, setAdding] = useState(false)
  return (
    <div className="card">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg">Oxirgi ishlar</h2>
        <button className="btn-primary" onClick={() => setAdding(true)}><Plus size={16} />Ish qo'shish</button>
      </div>
      {adding && <WorkForm id={id} onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload() }} />}
      <ErrorNote text={error} />
      {!data ? <Skeleton className="mt-4 h-40" /> : data.length === 0 ? (
        <Empty icon={ClipboardList} text="Hali ishlar yo'q. Botga ovoz yuboring." />
      ) : (
        <ul className="mt-4 divide-y divide-black/5">
          {data.map((a) => {
            const [Icon, label] = SOURCE[a.source] || SOURCE.web
            return (
              <li key={a.id} className="flex items-start gap-3 py-3 text-sm">
                <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-primary-light text-primary" title={label}><Icon size={16} /></span>
                <div className="min-w-0 flex-1">
                  <p className="font-semibold">{a.type}{a.field_name ? ` · ${a.field_name}` : ''}</p>
                  <p className="text-muted">{a.description}</p>
                  <p className="mt-1 text-xs text-muted">{dateTime(a.created_at)}</p>
                </div>
                <div className="space-y-1 text-right">
                  {a.quantity != null && <Badge>{a.quantity} {a.unit}</Badge>}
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
