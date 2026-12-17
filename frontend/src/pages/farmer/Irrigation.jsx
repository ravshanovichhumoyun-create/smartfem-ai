import { useState } from 'react'
import { Ban, CheckCircle2, CloudRain, Droplets, HelpCircle, Leaf, Sun } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { monthLabel } from '../../format'
import { Empty, ErrorNote, Skeleton } from '../../components/ui'
import { WaterFoot, m3 } from '../../components/WaterBits'
import WeatherCard from '../../components/WeatherCard'
import Reveal from '../../components/Reveal'

const REASON_ICON = { rain: CloudRain, rain_tomorrow: CloudRain, soil_ok: Leaf, needed: Droplets, heat: Sun }

/** Fermer: 7 kunlik sug'orish jadvali (sabab bilan), dala bo'yicha taxminiy suv va tejalgan suv. */
export default function Irrigation({ id }) {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll(`/api/farmers/${id}/irrigation`, 30000)
  const today = usePoll(`/api/farmers/${id}/today`, 60000)
  const [busy, setBusy] = useState(false)
  const [how, setHow] = useState(false)
  const day = (iso) => `${Number(iso.slice(8))} ${monthLabel(iso)}`
  const follow = () => { setBusy(true); api.post(`/api/farmers/${id}/irrigation/followed`, {}, { ok: 'toast.saved' }).then(reload).catch(() => {}).finally(() => setBusy(false)) }
  const s = data?.saved

  return (
    <div className="space-y-6">
      <h2 className="flex items-center gap-2 text-lg"><Droplets size={20} className="text-brand" />{t('water.mySchedule')}</h2>
      <ErrorNote text={error} />
      {today.data && (() => {
        const tw = today.data, w = tw.weather
        const deg = Math.round(tw.advice.kind === 'frost' ? w?.today.t_min : w?.today.t_max)
        return (
          <Reveal inView={false}>
            <WeatherCard data={tw}>
              <div className="flex gap-4"><Droplets className="mt-0.5 shrink-0 text-accent" size={24} />
                <div><p className="font-bold">{t('today.irrigation')}</p>
                  <p className="mt-1 text-sm text-white/95">{t(`advice.${tw.advice.kind}`, { defaultValue: tw.advice.text, mm: w?.rain_next_48h_mm, t: deg })}</p></div></div>
            </WeatherCard>
          </Reveal>
        )
      })()}
      {!data ? <Skeleton className="h-48" /> : !data.available || data.days.length === 0 ? <div className="card"><Empty icon={Droplets} text={t('water.noData')} /></div> : (
        <>
          <div className="card card-income flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="text-xl font-bold text-brand">{t('water.saved', { m3: m3(s.week_m3), pct: s.week_pct })}</p>
              <p className="mt-1 text-xs text-muted">{t('water.savedTotal', { m3: m3(s.total_m3) })} · {t('water.savedNote')}</p>
              <button className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-brand hover:underline" aria-expanded={how} onClick={() => setHow(!how)}><HelpCircle size={14} />{t('water.how')}</button>
              {how && (
                <div className="mt-3 max-w-xl space-y-1.5 rounded-xl bg-surface p-4 text-sm shadow-sm">
                  <p className="font-bold">{t('water.howTitle')}</p>
                  <ol className="list-decimal space-y-1 pl-5 text-muted">{[1, 2, 3, 4].map((n) => <li key={n}>{t(`water.how${n}`)}</li>)}</ol>
                </div>
              )}
            </div>
            <button className="btn-accent" disabled={busy || s.followed_today} onClick={follow}>
              <CheckCircle2 size={16} />{s.followed_today ? t('water.followedDone') : t('water.followed')}
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            {data.days.map((d, i) => {
              const Icon = d.irrigate ? Droplets : REASON_ICON[d.reason] ? REASON_ICON[d.reason] : Ban
              return (
                <div key={d.date} className={`card !p-4 ${d.irrigate ? 'ring-2 ring-primary/40' : ''}`}>
                  <p className="text-xs text-muted">{i === 0 ? t('water.today') : day(d.date)}</p>
                  <span className={`mt-2 grid h-9 w-9 place-items-center rounded-full ${d.irrigate ? 'bg-primary text-white' : 'bg-ink/5 text-muted'}`}><Icon size={18} /></span>
                  <p className="mt-2 text-sm font-bold">{d.irrigate ? (d.reason === 'heat' ? t('water.evening') : t('water.irrigate')) : t('water.skip')}</p>
                  <p className="mt-1 text-xs text-muted">{t(`water.reason_${d.reason}`)}</p>
                  {d.irrigate && <p className="mt-1 text-xs font-semibold text-brand">{m3(d.m3)} {t('water.m3')}</p>}
                </div>
              )
            })}
          </div>

          <div className="card">
            <h3 className="text-base">{t('water.perField')}</h3>
            {data.fields.length === 0 ? <Empty icon={Leaf} text={t('water.noFields')} /> : (
              <ul className="mt-3 divide-y divide-ink/5 text-sm">
                {data.fields.map((f) => (
                  <li key={f.field_id} className="flex items-center justify-between gap-3 py-3">
                    <span><span className="font-semibold">{f.name} · {tr('crop', f.crop)}</span><span className="block text-xs text-muted">{f.area_ha} {t('water.ha')}</span></span>
                    <span className="font-bold text-brand">{m3(f.week_m3)} {t('water.perWeek')}</span>
                  </li>
                ))}
                <li className="flex justify-between py-3 font-bold"><span>{t('water.weekTotal')}</span><span>{m3(data.week_m3)} {t('water.perWeek')}</span></li>
              </ul>
            )}
            {data.week_m3 === 0 && data.fields.length > 0 && <p className="mt-2 text-sm text-ok">{t('water.none7')}</p>}
          </div>
        </>
      )}
      <WaterFoot data={data} />
    </div>
  )
}
