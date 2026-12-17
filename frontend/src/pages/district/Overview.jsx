import { useState } from 'react'
import { Activity, Bug, Megaphone, Sprout, TriangleAlert, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import CountUp from '../../components/CountUp'
import { ErrorNote, Skeleton } from '../../components/ui'
import Alerts from './Alerts'
import Broadcast from './Broadcast'
import { CropsChart, DiseasesChart } from './Charts'

/** Umumiy ko'rinish: KPI, ogohlantirishlar, ekinlar va kasalliklar grafigi, xabar yuborish. */
export default function Overview() {
  const { t } = useTranslation()
  const summary = usePoll('/api/district/summary')
  const alerts = usePoll('/api/district/alerts')
  const crops = usePoll('/api/district/crops')
  const diag = usePoll('/api/district/diagnoses')
  const [msg, setMsg] = useState(null) // null: oyna yopiq, matn: oyna ochiq
  const s = summary.data
  const kpis = s && [
    [Users, t('district.kpiFarmers'), s.farmers, 0], [Activity, t('district.kpiActive'), s.active_farmers, 0],
    [Sprout, t('district.kpiArea'), s.total_area_ha, 1], [Bug, t('district.kpiDiagnoses'), s.diagnoses_14d, 0],
    [TriangleAlert, t('district.kpiAlerts'), s.open_alerts, 0],
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl">{s ? `${s.district_name}, ${s.region_name}` : t('panel.district')}</h1>
        <button className="btn-accent" onClick={() => setMsg('')}><Megaphone size={16} />{t('district.broadcast')}</button>
      </div>
      {msg !== null && <Broadcast initial={msg} onClose={() => setMsg(null)} />}
      <ErrorNote text={summary.error} />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        {!kpis ? [0, 1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-28" />) : kpis.map(([Icon, label, value, decimals], i) => (
          <Reveal key={label} inView={false} delay={i * 0.04} className="card !p-5 max-lg:last:col-span-2">
            <Icon className="text-brand" size={20} />
            <p className="mt-3 text-3xl font-bold"><CountUp to={value} decimals={decimals} /></p>
            <p className="text-xs text-muted">{label}</p>
          </Reveal>
        ))}
      </div>
      <Alerts poll={alerts} district={s?.district_name || ''} onNotify={setMsg} />
      <div className="grid gap-6 lg:grid-cols-2">
        <CropsChart crops={crops} />
        <DiseasesChart diag={diag} />
      </div>
    </div>
  )
}
