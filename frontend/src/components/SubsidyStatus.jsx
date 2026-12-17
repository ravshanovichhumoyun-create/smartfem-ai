import { useTranslation } from 'react-i18next'
import { Badge } from './ui'

const STEPS = ['submitted', 'review', 'approved']

/** Ariza holati: Yuborildi → Ko'rib chiqilmoqda → Tasdiqlandi (rad etilgan bo'lsa qizil belgi). */
export default function SubsidyStatus({ status }) {
  const { t } = useTranslation()
  if (status === 'rejected') return <Badge tone="bad">{t('subsidy.st_rejected')}</Badge>
  const at = STEPS.indexOf(status)
  return (
    <ol className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
      {STEPS.map((s, i) => (
        <li key={s} className="flex items-center gap-2">
          <span className={`flex items-center gap-1 ${i <= at ? 'font-semibold text-brand' : 'text-muted'}`}>
            <i className={`h-2 w-2 rounded-full ${i <= at ? 'bg-primary' : 'bg-ink/15'}`} />{t(`subsidy.st_${s}`)}
          </span>
          {i < STEPS.length - 1 && <span className="text-muted">→</span>}
        </li>
      ))}
    </ol>
  )
}
