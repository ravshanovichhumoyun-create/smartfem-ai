import { Activity, MapPin, Send, UserX, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { ErrorNote } from '../../components/ui'
import { Bar, Head, Stats, UnitTable } from './bits'

/** Fermerlar statistikasi: faol/nofaol, Telegram ulanganlar, holat. Ismlar ko'rsatilmaydi. */
export default function GovFarmers() {
  const { t } = useTranslation()
  const { url } = useGov()
  const { data, error } = usePoll(url('/api/gov/farmers'))
  const tot = data?.total
  const share = (v) => (tot?.total ? (v / tot.total) * 100 : 0)
  return (
    <div className="space-y-6">
      <Head icon={Users} title={t('gov.far.title')} />
      <ErrorNote text={error} />
      <Stats loading={!data} items={[[t('gov.far.total'), tot?.total, Users], [t('gov.far.active', { n: data?.active_days }), tot?.active, Activity],
        [t('gov.far.inactive', { n: data?.inactive_days }), tot?.inactive, UserX, '', 'bad'], [t('gov.far.linked'), tot?.linked, Send]]} />
      {tot && (
        <div className="card space-y-4">
          {[['linked', 'primary'], ['active', 'ok'], ['inactive', 'bad']].map(([k, tone]) => (
            <div key={k} className="space-y-1"><div className="flex justify-between text-sm"><span>{t(`gov.far.${k}Short`)}</span><b>{Math.round(share(tot[k]))}%</b></div><Bar pct={share(tot[k])} tone={tone} /></div>
          ))}
        </div>
      )}
      <UnitTable title={t('gov.byUnit')} data={data} emptyIcon={MapPin}
        cols={[['total', t('gov.far.total')], ['active', t('gov.far.activeShort')], ['inactive', t('gov.far.inactiveShort')], ['linked', t('gov.far.linkedShort')],
          ['red', t('gov.far.red'), (v) => (v > 0 ? <span className="font-semibold text-bad">{v}</span> : 0)]]} />
    </div>
  )
}
