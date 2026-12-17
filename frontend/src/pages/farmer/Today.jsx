import { CloudRain, Sun, Snowflake, Droplets, Wind, Thermometer, TriangleAlert, Sprout, ClipboardList } from 'lucide-react'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import CountUp from '../../components/CountUp'
import { Skeleton, Empty, ErrorNote, Badge } from '../../components/ui'
import { dateTime } from '../../format'

const ADVICE_ICON = { rain: CloudRain, heat: Sun, frost: Snowflake }

/** Bugungi holat: ob-havo, sug'orish maslahati, dalalar, tuman ogohlantirishlari. */
export default function Today({ id, onOpen }) {
  const today = usePoll(`/api/farmers/${id}/today`)
  const fields = usePoll(`/api/farmers/${id}/fields`)
  const t = today.data
  const w = t?.weather
  const Advice = ADVICE_ICON[t?.advice.kind] || Droplets

  return (
    <div className="space-y-6">
      <ErrorNote text={today.error || fields.error} />
      {!t ? <Skeleton className="h-48" /> : (
        <Reveal inView={false} className="card grid gap-6 md:grid-cols-2">
          <div>
            <p className="text-sm text-muted">{t.district_name}, {t.region_name}</p>
            {w ? (
              <>
                <p className="mt-2 text-5xl font-bold text-primary">{Math.round(w.temperature_c)}°</p>
                <p className="mt-1 text-sm">{w.condition}</p>
                <div className="mt-4 flex flex-wrap gap-4 text-sm text-muted">
                  <span className="flex items-center gap-1"><Thermometer size={14} />{Math.round(w.today.t_min)}…{Math.round(w.today.t_max)}°</span>
                  <span className="flex items-center gap-1"><Droplets size={14} />{w.humidity}%</span>
                  <span className="flex items-center gap-1"><Wind size={14} />{w.wind_ms} m/s</span>
                  <span className="flex items-center gap-1"><CloudRain size={14} />{w.rain_next_48h_mm} mm</span>
                </div>
              </>
            ) : <p className="mt-2 text-sm text-muted">Ob-havo hozircha olinmadi.</p>}
          </div>
          <div className="flex gap-4 rounded-xl bg-primary-light p-5">
            <Advice className="mt-0.5 shrink-0 text-primary" size={24} />
            <div><p className="font-bold">Sug'orish</p><p className="mt-1 text-sm">{t.advice.text}</p></div>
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
        <div className="card"><ClipboardList className="text-primary" size={20} />
          <p className="mt-3 text-4xl font-bold">{t ? <CountUp to={t.activities_today} /> : '–'}</p>
          <p className="text-sm text-muted">Bugungi ishlar</p></div>
        <div className="card"><Sprout className="text-primary" size={20} />
          <p className="mt-3 text-4xl font-bold">{fields.data ? <CountUp to={fields.data.length} /> : '–'}</p>
          <p className="text-sm text-muted">Dalalar</p></div>
      </div>

      <div className="card">
        <h2 className="text-lg">Dalalarim</h2>
        {!fields.data ? <Skeleton className="mt-4 h-20" /> : fields.data.length === 0 ? (
          <Empty icon={Sprout} text="Hali dalalar yo'q. Botga ovoz yuboring." />
        ) : (
          <ul className="mt-4 divide-y divide-black/5">
            {fields.data.map((f) => (
              <li key={f.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                <div><p className="font-semibold">{f.name} · {f.crop}</p>{f.stage && <p className="text-muted">{f.stage}</p>}</div>
                <Badge tone="primary">{f.area_ha} ga</Badge>
              </li>
            ))}
          </ul>
        )}
        <button onClick={() => onOpen('works')} className="mt-3 text-sm font-semibold text-primary">Oxirgi ishlar →</button>
      </div>
    </div>
  )
}
