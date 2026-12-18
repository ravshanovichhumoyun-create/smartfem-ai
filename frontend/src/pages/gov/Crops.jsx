import { Scale, Sprout, TriangleAlert, Wheat } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { Bar, Head, Stats, num } from './bits'

/** Ekinlar va hosil: hududdagi maydon/reja/hosil; respublika balansi (85%+ — ortiqcha, 60% dan past — tanqislik). */
export default function GovCrops() {
  const { t } = useTranslation()
  const { url } = useGov()
  const { data, error } = usePoll(url('/api/gov/crops'))
  return (
    <div className="space-y-6">
      <Head icon={Sprout} title={t('gov.crops.title')} />
      <ErrorNote text={error} />
      <Stats loading={!data} items={[[t('gov.crops.area'), data?.total_area_ha, Sprout, ` ${t('rOverview.ha')}`], [t('gov.crops.yield'), data?.total_yield_t, Wheat, ' t'],
        [t('gov.crops.surplus'), data?.surplus, TriangleAlert, '', 'bad'], [t('gov.crops.shortage'), data?.shortage, Scale]]} />
      <div className="card min-w-0 !p-0">
        <h2 className="px-6 pt-6 text-lg">{t('gov.crops.balance')}</h2>
        {!data ? <Skeleton className="m-6 h-48" /> : data.items.length === 0 ? <Empty icon={Sprout} text={t('gov.noData')} /> : (
          <div className="overflow-x-auto">
            <table className="mt-3 w-full min-w-[36rem] text-left text-sm">
              <thead className="text-xs text-muted"><tr>
                <th className="px-6 py-2 font-semibold">{t('gov.crops.crop')}</th>
                {['area', 'planned', 'yield'].map((k) => <th key={k} className="px-3 py-2 text-right font-semibold">{t(`gov.crops.${k}`)}</th>)}
                <th className="w-52 px-3 py-2 font-semibold">{t('gov.crops.balance')}</th>
              </tr></thead>
              <tbody>
                {data.items.map((c) => (
                  <tr key={c.crop} className="border-t border-ink/5">
                    <td className="px-6 py-2.5 font-semibold">{tr('crop', c.crop)}</td>
                    <td className="px-3 py-2.5 text-right">{num(c.area_ha)}</td><td className="px-3 py-2.5 text-right">{num(c.planned_ha)}</td>
                    <td className="px-3 py-2.5 text-right">{c.expected_yield_t == null ? '–' : num(c.expected_yield_t)}</td>
                    <td className="px-3 py-2.5">
                      {c.balance_pct == null ? '–' : (
                        <div className="space-y-1">
                          <div className="flex items-center justify-between gap-2 text-xs"><b>{c.balance_pct}%</b>
                            {c.surplus && <Badge tone="bad">⚠️ {t('gov.crops.surplusTag')}</Badge>}{c.shortage && <Badge tone="warn">{t('gov.crops.shortageTag')}</Badge>}</div>
                          <Bar pct={c.balance_pct} tone={c.surplus ? 'bad' : c.shortage ? 'warn' : 'ok'} />
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
