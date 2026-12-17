import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { ArrowRight, CloudRain, Droplets, Megaphone, Thermometer } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Area, AreaChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { useTheme } from '../../theme'
import { monthLabel } from '../../format'
import CountUp from '../../components/CountUp'
import { Empty, ErrorNote, Skeleton } from '../../components/ui'
import { DemoLimit, HistoryBanner, ModeSwitch, PeriodSwitch, useMode, RecStatus, StatusPill, usePeriod, WATER_COLORS, WaterFoot, m3 } from '../../components/WaterBits'

/** Tuman "Suv" sahifasi: o'z indeksi, 7 kunlik grafik, iqlim, ekinlar, dalalar xaritasi, tavsiyalar, fermerlarga xabar. */
export default function DistrictWater({ notify }) {
  const { t } = useTranslation()
  const { dark } = useTheme()
  const [period, setPeriod] = usePeriod()
  const [mode, setMode] = useMode()
  const { data, error } = usePoll(`/api/district/water?period=${period}&mode=${mode}`, 30000)
  const mapData = usePoll('/api/district/map', 60000)
  const el = useRef(null)
  const map = useRef(null)
  const layer = useRef(null)
  const b = data?.balance
  const c = data?.climate
  const tick = dark ? '#96AA9D' : '#6B7570'
  const day = (iso) => `${Number(iso.slice(8))} ${monthLabel(iso)}`

  useEffect(() => {
    map.current = L.map(el.current, { scrollWheelZoom: false }).setView([41.39, 69.47], 11)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map.current)
    layer.current = L.layerGroup().addTo(map.current)
    return () => { map.current.remove(); map.current = null }
  }, [])

  const color = WATER_COLORS[b?.status || 'none']
  const pts = mapData.data?.points
  useEffect(() => {
    if (!pts || !map.current) return
    layer.current.clearLayers()
    pts.forEach((p) => L.circleMarker([p.lat, p.lon], { radius: 5 + Math.min(8, Math.sqrt(p.area_ha)), color: '#fff', weight: 1.5, fillColor: color, fillOpacity: 0.85 })
      .bindTooltip(`${p.name} · ${tr('crop', p.crop)} · ${p.area_ha} ${t('water.ha')}`).addTo(layer.current))
    if (pts.length) map.current.fitBounds(L.latLngBounds(pts.map((p) => [p.lat, p.lon])), { padding: [30, 30], maxZoom: 13 })
  }, [pts, color, t])

  const stat = (Icon, label, value) => (
    <div className="rounded-xl bg-primary-light/60 p-4 dark:bg-primary/10"><Icon size={16} className="text-brand" /><p className="mt-2 text-lg font-bold">{value}</p><p className="text-xs text-muted">{label}</p></div>
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 text-lg"><Droplets size={20} className="text-brand" />{t('water.title')}{data && <span className="text-sm font-normal text-muted">· {data.district.name}</span>}</h2>
        <div className="flex flex-wrap gap-3"><PeriodSwitch value={period} onChange={setPeriod} /><ModeSwitch value={mode} onChange={setMode} /></div>
      </div>
      <HistoryBanner period={period} />
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-48" /> : !data.available ? <div className="card"><Empty icon={Droplets} text={t('water.noData')} /></div> : (
        <>
          <div className="card grid gap-6 md:grid-cols-3">
            <div className="flex items-center gap-5">
              <span className="grid h-24 w-24 shrink-0 place-items-center rounded-full text-3xl font-bold text-white" style={{ background: color }}>
                {b.index == null ? '–' : <CountUp to={Math.min(b.index, 99)} decimals={2} />}
              </span>
              <div><p className="text-sm text-muted">{t('water.index')}</p><StatusPill status={b.status} />
                <p className="mt-2 text-xs text-muted">{data.district.basin} · {data.district.canal_system}</p></div>
            </div>
            <div className="grid grid-cols-2 gap-3 md:col-span-2">
              {stat(Droplets, t('water.demand'), `${m3(b.demand_m3)} ${t('water.m3')}`)}
              {stat(Droplets, t('water.available'), `${m3(b.available_m3)} ${t('water.m3')}`)}
              {stat(CloudRain, t('water.rainForecast'), `${c.rain_next_7d} ${t('water.mm')}`)}
              {stat(CloudRain, t('water.rainPast'), `${c.rain_past_7d} ${t('water.mm')}`)}
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {stat(Droplets, t('water.soil07'), `${(c.soil_0_7 * 100).toFixed(0)}%`)}
            {stat(Droplets, t('water.soil728'), `${(c.soil_7_28 * 100).toFixed(0)}%`)}
            {stat(Droplets, t('water.et0'), `${c.et0_today} ${t('water.mm')}`)}
            {stat(Thermometer, t('water.temp'), `${Math.round(c.t_min)}° / ${Math.round(c.t_max)}°`)}
          </div>
          <div className="card flex flex-wrap items-center justify-between gap-3 text-sm">
            <span><span className="font-semibold">{t('water.canalLimit')}:</span> {m3(b.canal_limit_m3_day)} {t('water.m3day')} · {t('water.indexNatural')}: {b.index_natural ?? '–'}</span>
            <DemoLimit />
          </div>

          {data.message && (
            <div className="card flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm font-semibold">{data.message}</p>
              <button className="btn-accent" onClick={() => notify({ audience: 'all', message: data.message })}><Megaphone size={16} />{c.rain_tomorrow >= 5 ? t('water.tomorrowRain') : t('water.sendFarmers')}</button>
            </div>
          )}

          <div className="card">
            <h3 className="text-base">{t('water.chart')}</h3>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.daily.map((d) => ({ ...d, name: day(d.date) }))} margin={{ left: 0, right: 8 }}>
                  <CartesianGrid vertical={false} stroke={dark ? '#ffffff1a' : '#00000010'} />
                  <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} />
                  <YAxis tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} tickFormatter={m3} width={56} />
                  <Tooltip formatter={(v) => `${m3(v)} ${t('water.m3')}`} contentStyle={{ background: dark ? '#102017' : '#fff', borderRadius: 12, border: 'none' }} />
                  <Legend wrapperStyle={{ fontSize: 12, color: tick }} />
                  <Area animationDuration={900} type="monotone" dataKey="demand_cum_m3" name={t('water.chartDemand')} stroke="#E8A93B" fill="#E8A93B" fillOpacity={0.2} />
                  <Area animationDuration={900} type="monotone" dataKey="available_cum_m3" name={t('water.chartAvail')} stroke="#1F7A4D" fill="#1F7A4D" fillOpacity={0.2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card overflow-x-auto !p-4">
              <h3 className="px-2 text-base">{t('water.crops')}</h3>
              <table className="mt-2 w-full min-w-[420px] text-left text-sm">
                <thead className="text-xs text-muted"><tr>{['Crop', 'Area', 'Kc', 'Etc', 'Demand'].map((k) => <th key={k} className="px-2 py-2 font-semibold">{t(`water.col${k}`)}</th>)}</tr></thead>
                <tbody className="divide-y divide-ink/5">
                  {data.crops.map((r) => (
                    <tr key={r.crop}><td className="px-2 py-2.5 font-semibold">{tr('crop', r.crop)}</td><td className="px-2">{r.area_ha}</td><td className="px-2">{r.kc}</td><td className="px-2">{r.etc_mm}</td><td className="px-2">{m3(r.demand_m3)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="card">
              <h3 className="text-base">{t('water.peers')}</h3>
              <ul className="mt-3 divide-y divide-ink/5 text-sm">
                {data.peers.map((p) => (
                  <li key={p.id} className="flex items-center justify-between gap-3 py-2.5"><span className={p.id === data.district.id ? 'font-bold' : ''}>{p.name}</span><StatusPill status={p.status} /></li>
                ))}
              </ul>
            </div>
          </div>

          <div className="card">
            <h3 className="text-base">{t('water.recs')}</h3>
            <p className="mt-1 text-xs text-muted">{t('water.recNote')}</p>
            {data.recommendations.length === 0 ? <p className="mt-3 text-sm text-muted">{t(mode === 'natural' ? 'water.recsNatural' : 'water.noRecs')}</p> : (
              <ul className="mt-3 space-y-2 text-sm">
                {data.recommendations.map((r) => (
                  <li key={`${r.from_id}-${r.to_id}`} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-primary-light/60 p-3 dark:bg-primary/10">
                    <span className="flex flex-wrap items-center gap-1.5 font-semibold">{r.from_name}<ArrowRight size={14} />{r.to_name} · ~{m3(r.volume_m3_day)} {t('water.m3day')}</span>
                    {period === 'live' && <RecStatus status={r.status} />}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}

      <div className="card !p-3">
        <h3 className="px-2 pb-2 text-base">{t('water.map')}</h3>
        <div ref={el} className="map-box h-72 overflow-hidden rounded-xl bg-ink/5" />
        {mapData.data && mapData.data.points.length === 0 && <p className="px-2 pt-2 text-sm text-muted">{t('water.mapEmpty')}</p>}
      </div>
      <WaterFoot data={data} />
    </div>
  )
}
