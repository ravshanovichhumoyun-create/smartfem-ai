import { Gift, Phone, Ticket } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import Reveal from '../../components/Reveal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

/** Tumandagi hamkor do'konlar chegirmalari. */
export default function Partners({ id }) {
  const { t } = useTranslation()
  const { data, error } = usePoll(`/api/farmers/${id}/partners`, 30000)
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-bold">{t('deals.title')}</h2>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? (
        <div className="card"><Empty icon={Gift} text={t('deals.empty')} /></div>
      ) : (
        <div className="grid gap-6 sm:grid-cols-2">
          {data.map((p, i) => (
            <Reveal key={p.id} delay={Math.min(i, 5) * 0.04} inView={false} className="card">
              <div className="flex items-start justify-between gap-3">
                <div><p className="font-bold">{p.name}</p><p className="text-sm text-muted">{p.district_name}</p></div>
                <span className="text-2xl font-bold text-brand">{p.discount_percent}%</span>
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-2 text-sm">
                <Badge tone="primary">{tr('category', p.category)}</Badge>
                <span className="flex items-center gap-1 text-muted"><Ticket size={14} />{p.promo_code}</span>
                <a href={`tel:${p.phone}`} className="flex items-center gap-1 text-muted"><Phone size={14} />{p.phone}</a>
              </div>
            </Reveal>
          ))}
        </div>
      )}
    </div>
  )
}
