import { Activity, Bug, LifeBuoy, Megaphone, Sprout, Stethoscope, TriangleAlert, UserX, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import CountUp from '../../components/CountUp'
import { ErrorNote, Skeleton } from '../../components/ui'
import Weather from './Weather'
import { CropsChart, DiseasesChart } from './Charts'

/** Umumiy ko'rinish: KPI (bosilsa tegishli bo'limga o'tadi), ob-havo xavfi, ekinlar va kasalliklar. */
export default function Overview({ summary, go, notify }) {
  const { t } = useTranslation()
  const crops = usePoll('/api/district/crops')
  const diag = usePoll('/api/district/diagnoses')
  const s = summary.data
  // [ikonka, yorliq, qiymat, o'nlik, o'tiladigan bo'lim, urg'u]
  const kpis = s && [
    [Users, t('district.kpiFarmers'), s.farmers, 0, 'farmers'], [Activity, t('district.kpiActive'), s.active_farmers, 0],
    [UserX, t('dp.kpiInactive'), s.inactive_farmers, 0, 'farmers', s.inactive_farmers > 0], [Sprout, t('district.kpiArea'), s.total_area_ha, 1, 'crops'],
    [Bug, t('district.kpiDiagnoses'), s.diagnoses_14d, 0], [TriangleAlert, t('district.kpiAlerts'), s.open_alerts, 0, 'alerts', s.open_alerts > 0],
    [Stethoscope, t('dp.kpiAgro'), s.agronomist_pending, 0, 'agro', s.agronomist_pending > 0], [LifeBuoy, t('district.help'), s.help_needed, 0, 'farmers'],
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl">{s ? `${s.district_name}, ${s.region_name}` : t('panel.district')}</h1>
        <button className="btn-accent" onClick={() => notify({})}><Megaphone size={16} />{t('district.broadcast')}</button>
      </div>
      <ErrorNote text={summary.error} />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {!kpis ? [0, 1, 2, 3, 4, 5, 6, 7].map((i) => <Skeleton key={i} className="h-28" />) : kpis.map(([Icon, label, value, decimals, tab, hot], i) => (
          <Reveal key={label} inView={false} delay={i * 0.03}>
            <button disabled={!tab} onClick={() => go(tab)} className={`card ${hot ? 'card-outgo' : ['card-income', 'card-gold', 'card', 'card-income'][i % 4]} block w-full !p-5 text-left ${tab ? 'transition hover:-translate-y-px hover:shadow-md' : 'cursor-default'}`}>
              <Icon className={hot ? 'text-outgo' : ['text-income', 'text-gold', 'text-brand', 'text-income'][i % 4]} size={22} />
              <p className={`kpi mt-3 ${hot ? 'text-outgo' : ['text-income', 'text-gold', 'text-brand', 'text-income'][i % 4]}`}><CountUp to={value} decimals={decimals} /></p>
              <p className="text-xs font-semibold text-muted">{label}</p>
            </button>
          </Reveal>
        ))}
      </div>
      <Weather notify={notify} />
      <div className="grid gap-6 lg:grid-cols-2">
        <CropsChart crops={crops} />
        <DiseasesChart diag={diag} />
      </div>
    </div>
  )
}
