import { BellRing, MapPin, ShieldAlert, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { dateTime } from '../../format'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { Head, Stats, UnitTable } from './bits'

const LEVEL = { high: 'bad', medium: 'warn', low: 'ok' }
const STATUS = { open: 'bad', seen: 'warn', action: 'primary', closed: 'muted' }

/** Ogohlantirishlar: kasallik tarqalishi hududlar bo'yicha (tumanlardagilar yig'indisi). */
export default function GovAlerts() {
  const { t } = useTranslation()
  const { url } = useGov()
  const { data, error } = usePoll(url('/api/gov/alerts'))
  return (
    <div className="space-y-6">
      <Head icon={TriangleAlert} title={t('gov.alerts.title')} />
      <ErrorNote text={error} />
      <Stats loading={!data} items={[[t('gov.alerts.open'), data?.open, BellRing, '', 'bad'], [t('gov.alerts.high'), data?.high, ShieldAlert, '', 'bad'],
        [t('gov.alerts.diseases'), data?.diseases.length, TriangleAlert]]} />
      {data?.diseases.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {data.diseases.map((d) => <Badge key={d.disease} tone="bad">{tr('disease', d.disease)} · {d.alerts}</Badge>)}
        </div>
      )}
      <div className="card">
        <h2 className="text-lg">{t('gov.alerts.list')}</h2>
        {!data ? <Skeleton className="mt-4 h-40" /> : data.items.length === 0 ? <Empty icon={BellRing} text={t('gov.alerts.none')} /> : (
          <ul className="mt-3 divide-y divide-ink/5 text-sm">
            {data.items.map((a) => (
              <li key={a.id} className="space-y-1 py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 font-semibold"><MapPin size={14} className="text-brand" />{a.district} · {a.region}</span>
                  <span className="flex gap-1.5"><Badge tone={LEVEL[a.level] || 'muted'}>{tr('disease', a.disease) || a.level}</Badge><Badge tone={STATUS[a.status] || 'muted'}>{t(`gov.alerts.st.${a.status}`)}</Badge></span>
                </div>
                <p className="text-muted">{a.message}</p>
                {a.note && <p className="text-xs italic text-muted">“{a.note}”</p>}
                <p className="text-[11px] text-muted">{dateTime(a.created_at)} · {t('gov.alerts.farmers', { n: a.farmers_count })}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
      <UnitTable title={t('gov.byUnit')} data={data} error={null} emptyIcon={MapPin}
        cols={[['open', t('gov.alerts.open'), (v) => (v > 0 ? <Badge tone="bad">{v}</Badge> : 0)], ['high', t('gov.alerts.high')]]} />
    </div>
  )
}
