import { CloudRain, Sun, Snowflake, Droplets, TriangleAlert, Sprout, ClipboardList } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import Reveal from '../../components/Reveal'
import CountUp from '../../components/CountUp'
import { Skeleton, Empty, ErrorNote, Badge } from '../../components/ui'
import { dateTime } from '../../format'
import SurveyCard from './SurveyCard'
import WeatherCard from '../../components/WeatherCard'

const ADVICE_ICON = { rain: CloudRain, heat: Sun, frost: Snowflake }

/** Bugungi holat: ob-havo, sug'orish maslahati, dalalar, tuman ogohlantirishlari. */
export default function Today({ id, onOpen }) {
  const { t: tt } = useTranslation()
  const today = usePoll(`/api/farmers/${id}/today`)
  const fields = usePoll(`/api/farmers/${id}/fields`)
  const t = today.data
  const w = t?.weather
  const Advice = ADVICE_ICON[t?.advice.kind] || Droplets
  // Maslahat matni serverda o'zbekcha tayyorlanadi; tarjima uchun turi va raqamlaridan o'zimiz yig'amiz
  const degrees = Math.round(t?.advice.kind === 'frost' ? w?.today.t_min : w?.today.t_max)
  const adviceText = !t ? '' : tt(`advice.${t.advice.kind}`, { defaultValue: t.advice.text, mm: w?.rain_next_48h_mm, t: degrees })

  return (
    <div className="space-y-6">
      <ErrorNote text={today.error || fields.error} />
      <SurveyCard id={id} />
      {!t ? <Skeleton className="h-48" /> : (
        <Reveal inView={false}>
          <WeatherCard data={t}>
            <div className="flex gap-4">
              <Advice className="mt-0.5 shrink-0 text-accent" size={24} />
              <div><p className="font-bold">{tt('today.irrigation')}</p><p className="mt-1 text-sm text-white/95">{adviceText}</p></div>
            </div>
          </WeatherCard>
        </Reveal>
      )}

      {t?.district_alerts.map((a) => (
        <Reveal key={a.id} inView={false} className="flex items-start gap-3 rounded-2xl bg-warn/15 p-4 text-sm">
          <TriangleAlert className="mt-0.5 shrink-0 text-warn" size={18} />
          <div><p>{a.message}</p><p className="mt-1 text-xs text-muted">{dateTime(a.created_at)}</p></div>
        </Reveal>
      ))}

      <div className="grid gap-6 sm:grid-cols-2">
        <div className="card card-gold"><ClipboardList className="text-gold" size={22} />
          <p className="kpi mt-3 text-gold">{t ? <CountUp to={t.activities_today} /> : '–'}</p>
          <p className="text-sm text-muted">{tt('today.todayWorks')}</p></div>
        <div className="card card-income"><Sprout className="text-income" size={22} />
          <p className="kpi mt-3 text-income">{fields.data ? <CountUp to={fields.data.length} /> : '–'}</p>
          <p className="text-sm text-muted">{tt('today.fields')}</p></div>
      </div>

      <div className="card">
        <h2 className="text-lg">{tt('today.myFields')}</h2>
        {!fields.data ? <Skeleton className="mt-4 h-20" /> : fields.data.length === 0 ? (
          <Empty icon={Sprout} text={tt('today.noFields')} />
        ) : (
          <ul className="mt-4 divide-y divide-ink/5">
            {fields.data.map((f) => (
              <li key={f.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                <div><p className="font-semibold">{f.name} · {tr('crop', f.crop)}</p>{f.stage && <p className="text-muted">{tr('stage', f.stage)}</p>}</div>
                <Badge tone="primary">{f.area_ha} {tt('common.ga')}</Badge>
              </li>
            ))}
          </ul>
        )}
        <button onClick={() => onOpen('works')} className="mt-3 text-sm font-semibold text-brand">{tt('today.lastWorks')} →</button>
      </div>
    </div>
  )
}
