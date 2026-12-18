import { Clock, FileCheck2, Landmark, MapPin, Percent } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { Empty, ErrorNote, Skeleton } from '../../components/ui'
import { Bar, Head, Stats, UnitTable, num } from './bits'

/** Subsidiya statistikasi: arizalar holati, dasturlar, hududlar (fermer ismi va summa yo'q). */
export default function GovSubsidies() {
  const { t } = useTranslation()
  const { url } = useGov()
  const { data, error } = usePoll(url('/api/gov/subsidies'))
  const st = data?.status
  return (
    <div className="space-y-6">
      <Head icon={Landmark} title={t('gov.sub.title')} />
      <ErrorNote text={error} />
      <Stats loading={!data} items={[[t('gov.sub.total'), data?.total, Landmark], [t('gov.sub.pending'), st && st.submitted + st.review, Clock],
        [t('gov.sub.approved'), st?.approved, FileCheck2], [t('gov.sub.approval'), data?.approval_pct, Percent, '%']]} />
      <div className="card">
        <h2 className="text-lg">{t('gov.sub.programs')}</h2>
        {!data ? <Skeleton className="mt-4 h-32" /> : data.total === 0 ? <Empty icon={Landmark} text={t('gov.sub.none')} /> : (
          <ul className="mt-3 space-y-4 text-sm">
            {data.programs.map((p) => {
              const n = p.submitted + p.review + p.approved + p.rejected
              return (
                <li key={p.code} className="space-y-1.5">
                  <div className="flex justify-between gap-2"><span className="font-semibold">{t(`subsidy.p_${p.code}`, { defaultValue: p.name })}</span><span className="text-muted">{n}</span></div>
                  <Bar pct={n ? (p.approved / n) * 100 : 0} tone="ok" />
                  <p className="text-xs text-muted">{['submitted', 'review', 'approved', 'rejected'].map((s) => `${t(`gov.sub.st.${s}`)}: ${num(p[s])}`).join(' · ')}</p>
                </li>
              )
            })}
          </ul>
        )}
        {data?.avg_days != null && <p className="mt-4 text-xs text-muted">{t('gov.sub.avgDays', { n: data.avg_days })}</p>}
      </div>
      <UnitTable title={t('gov.byUnit')} data={data} emptyIcon={MapPin}
        cols={[['total', t('gov.sub.total')], ['review', t('gov.sub.st.review')], ['approved', t('gov.sub.st.approved')], ['rejected', t('gov.sub.st.rejected')], ['area_ha', t('rOverview.kpiArea')]]} />
    </div>
  )
}
