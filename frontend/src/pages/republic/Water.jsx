import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { ArrowRight, Droplets, Send, TriangleAlert, Waves } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import CountUp from '../../components/CountUp'
import { Empty, ErrorNote, Skeleton } from '../../components/ui'
import { DemoLimit, HistoryBanner, ModeSwitch, PeriodSwitch, useMode, RecStatus, StatusPill, usePeriod, WATER_COLORS, WaterFoot, m3 } from '../../components/WaterBits'

/** Doira kattaligi maydonga qarab (piksel). */
const radius = (ha) => Math.min(26, 7 + Math.sqrt(ha || 0) * 1.1)

/** Popup matni DOM orqali yasaladi (innerHTML emas). */
function popup(d, t) {
  const box = document.createElement('div')
  const add = (text, bold) => { const el = document.createElement(bold ? 'strong' : 'div'); el.textContent = text; box.appendChild(el) }
  add(`${d.name}`, true)
  add(`${t('water.index')}: ${d.index ?? '–'} · ${t(`water.${d.status}`)}`)
  add(`${t('water.demand')}: ${m3(d.demand_m3)} ${t('water.m3')}`)
  add(`${t('water.available')}: ${m3(d.available_m3)} ${t('water.m3')}`)
  add(`${t('water.indexNatural')}: ${d.index_natural ?? '–'} · ${t('water.canalLimit')}: ${m3(d.canal_limit_m3_day)} ${t('water.m3day')} (${t('water.demoLimit')})`)
  add(`${t('water.rainForecast')}: ${d.rain_next_7d ?? '–'} ${t('water.mm')}`)
  add(`${t('water.basin')}: ${d.basin} · ${d.canal_system}`)
  return box
}

/** Respublika "Suv" sahifasi: KPI, xarita (tuman doiralari), eng zor 5 tuman, tavsiyalar, viloyat filtri. */
export default function RepublicWater() {
  const { t } = useTranslation()
  const [region, setRegion] = useState('')
  const [period, setPeriod] = usePeriod()
  const [mode, setMode] = useMode()
  const { data, error, reload } = usePoll(`/api/republic/water?period=${period}&mode=${mode}${region ? `&region_id=${region}` : ''}`, 30000)
  const hist = period === 'july'
  const el = useRef(null)
  const map = useRef(null)
  const layer = useRef(null)
  const sig = useRef('')
  const fitFor = useRef(null) // xarita qaysi filtr uchun moslangan

  useEffect(() => {
    map.current = L.map(el.current, { scrollWheelZoom: true }).setView([41.2, 64.5], 6)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map.current)
    layer.current = L.layerGroup().addTo(map.current)
    return () => { map.current.remove(); map.current = null }
  }, [])

  useEffect(() => {
    if (!data || !map.current) return
    const next = JSON.stringify(data.districts) + t('water.index') + region + data.mode
    if (next === sig.current) return // o'zgarmasa qayta chizilmaydi (ochiq oyna yopilmasin)
    sig.current = next
    layer.current.clearLayers()
    data.districts.forEach((d) => {
      L.circleMarker([d.lat, d.lon], { radius: radius(d.area_ha), color: '#fff', weight: 2, fillColor: WATER_COLORS[d.status], fillOpacity: 0.8 })
        .bindPopup(() => popup(d, t)).addTo(layer.current)
    })
    if (fitFor.current !== region && data.districts.length) {
      fitFor.current = region
      map.current.fitBounds(L.latLngBounds(data.districts.map((d) => [d.lat, d.lon])), { padding: [30, 30], maxZoom: 9 })
    }
  }, [data, t, region])

  const send = (r) => api.post('/api/republic/water/recommendations', { from_id: r.from_id, to_id: r.to_id }).then(reload).catch(() => {})
  const done = (r) => api.patch(`/api/republic/water/recommendations/${r.id}`, { status: 'done' }).then(reload).catch(() => {})
  const kpi = data?.kpi

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-2xl"><Droplets className="text-brand" />{t('water.title')}</h1>
        <div className="flex flex-wrap items-center gap-3">
        <PeriodSwitch value={period} onChange={setPeriod} />
        <ModeSwitch value={mode} onChange={setMode} />
        <select className="input !w-auto" value={region} onChange={(e) => setRegion(e.target.value)} aria-label={t('water.region')}>
          <option value="">{t('water.allRegions')}</option>
          {data?.regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
        </div>
      </div>
      <HistoryBanner period={period} />
      <ErrorNote text={error} />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[['kpiRed', kpi?.red_count, '', TriangleAlert], ['kpiDeficit', kpi?.deficit_m3, ` ${t('water.m3')}`, Droplets], ['kpiSave', kpi?.savable_m3, ` ${t('water.m3')}`, Waves]].map(([k, v, unit, Icon]) => (
          <div key={k} className="card flex items-center gap-4">
            <span className="icon-chip h-12 w-12"><Icon size={22} /></span>
            <div><p className="text-3xl font-bold">{v == null ? '–' : <CountUp to={v} suffix={unit} />}</p><p className="text-sm text-muted">{t(`water.${k}`)}</p></div>
          </div>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-3 xl:col-span-2">
          <div className="map-box h-[55vh] min-h-80 overflow-hidden rounded-2xl bg-ink/5 shadow-sm" ref={el} />
          <p className="flex flex-wrap items-center gap-4 text-xs text-muted">
            {['red', 'yellow', 'green'].map((s) => <span key={s} className="flex items-center gap-1.5"><i className="h-3 w-3 rounded-full" style={{ background: WATER_COLORS[s] }} />{t(`water.${s}`)}</span>)}
            <span>{t('water.legend')}</span>
          </p>
        </div>

        <div className="space-y-6">
          <div className="card">
            <h2 className="text-lg">{t('water.worst')}</h2>
            {!data ? <Skeleton className="mt-4 h-32" /> : data.worst.length === 0 ? <Empty icon={Droplets} text={t('water.noData')} /> : (
              <ol className="mt-3 divide-y divide-ink/5 text-sm">
                {data.worst.map((d) => (
                  <li key={d.id} className="flex items-center justify-between gap-3 py-2.5">
                    <span className="min-w-0"><span className="block truncate font-semibold">{d.name}</span><span className="text-xs text-muted">{d.index}</span></span>
                    <StatusPill status={d.status} />
                  </li>
                ))}
              </ol>
            )}
          </div>

          <div className="card">
            <h2 className="text-lg">{t('water.recs')}</h2>
            <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">{t('water.recNote')}<DemoLimit /></p>
            {!data ? <Skeleton className="mt-4 h-32" /> : data.recommendations.length === 0 ? <p className="mt-4 text-sm text-muted">{t(mode === 'natural' ? 'water.recsNatural' : 'water.noRecs')}</p> : (
              <ul className="mt-3 space-y-3">
                {data.recommendations.map((r) => (
                  <li key={`${r.from_id}-${r.to_id}`} className="rounded-xl bg-primary-light/60 p-3 text-sm dark:bg-primary/10">
                    <div className="flex items-start justify-between gap-2">
                      <p className="flex flex-wrap items-center gap-1.5 font-semibold">{r.from_name}<ArrowRight size={14} />{r.to_name}</p>
                      {!hist && <RecStatus status={r.status} />}
                    </div>
                    <p className="mt-1 text-xs text-muted">~{m3(r.volume_m3_day)} {t('water.m3day')} · {r.canal_system}</p>
                    {!hist && r.status === 'new' && <button className="btn-accent mt-3 !px-3 !py-2 !text-xs" onClick={() => send(r)}><Send size={14} />{t('water.sendBoard')}</button>}
                    {!hist && r.status === 'sent' && <button className="btn-ghost mt-3 !px-3 !py-2 !text-xs" onClick={() => done(r)}>{t('water.markDone')}</button>}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
      <WaterFoot data={data} />
    </div>
  )
}
