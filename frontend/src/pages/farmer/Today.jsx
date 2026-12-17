import { CloudRain, Sun, Snowflake, Droplets, Wind, Thermometer, TriangleAlert, Sprout, ClipboardList } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import Reveal from '../../components/Reveal'
import CountUp from '../../components/CountUp'
import { Skeleton, Empty, ErrorNote, Badge } from '../../components/ui'
import { dateTime } from '../../format'
import SurveyCard from './SurveyCard'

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
        <Reveal inView={false} className="card grid gap-6 md:grid-cols-2">
          <div>
            <p className="text-sm text-muted">{t.district_name}, {t.region_name}</p>
            {w ? (
              <>
                <p className="mt-2 text-5xl font-bold text-brand">{Math.round(w.temperature_c)}°</p>
                <p className="mt-1 text-sm">{tt(`weather.${w.condition}`, { defaultValue: w.condition })}</p>
                <div className="mt-4 flex flex-wrap gap-4 text-sm text-muted">
                  <span className="flex items-center gap-1"><Thermometer size={14} />{Math.round(w.today.t_min)}…{Math.round(w.today.t_max)}°</span>
                  <span className="flex items-center gap-1"><Droplets size={14} />{w.humidity}%</span>
                  <span className="flex items-center gap-1"><Wind size={14} />{w.wind_ms} m/s</span>
                  <span className="flex items-center gap-1"><CloudRain size={14} />{w.rain_next_48h_mm} mm</span>
                </div>
              </>
            ) : <p className="mt-2 text-sm text-muted">{tt('today.noWeather')}</p>}
          </div>
          <div className="flex gap-4 rounded-xl bg-primary-light p-5">
            <Advice className="mt-0.5 shrink-0 text-brand" size={24} />
            <div><p className="font-bold">{tt('today.irrigation')}</p><p className="mt-1 text-sm">{adviceText}</p></div>
          </div>
        </Reveal>
      )}

      {t?.district_alerts.map((a) => (
        <Reveal key={a.id} inView={false} className="flex items-start gap-3 rounded-2xl bg-warn/15 p-4 text-sm">
          <TriangleAlert className="mt-0.5 shrink-0 text-warn" size={18} />
          <div><p>{a.message}</p><p className="mt-1 text-xs text-muted">{dateTime(a.created_at)}</p></div>
        </Reveal>
      ))}

      <div className="grid gap-6 sm:grid-cols-2">
        <div className="card"><ClipboardList className="text-brand" size={20} />
          <p className="mt-3 text-4xl font-bold">{t ? <CountUp to={t.activities_today} /> : '–'}</p>
          <p className="text-sm text-muted">{tt('today.todayWorks')}</p></div>
        <div className="card"><Sprout className="text-brand" size={20} />
          <p className="mt-3 text-4xl font-bold">{fields.data ? <CountUp to={fields.data.length} /> : '–'}</p>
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
