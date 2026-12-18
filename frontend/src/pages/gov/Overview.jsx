import { Fragment, useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { Activity, BellRing, ChevronDown, ChevronRight, Leaf, Map as MapIcon, Ruler, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { dateTime } from '../../format'
import CountUp from '../../components/CountUp'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

const num = (n) => Math.round(n || 0).toLocaleString('ru-RU')
/** Xarita doirasi rangi: ogohlantirish bor — qizil, qizil holatli fermer bor — sariq, aks holda yashil. */
const tone = (r) => (r.alerts > 0 ? '#D64545' : r.red > 0 ? '#E8A317' : '#22A06B')
const LEVEL = { high: 'bad', medium: 'warn', low: 'ok' }

/** Respublika bosh sahifasi: KPI, viloyatlar xaritasi va jadvali (bosilsa tumanlari), so'nggi ogohlantirishlar. Moliyasiz. */
export default function GovOverview() {
  const { t } = useTranslation()
  const { url, qs } = useGov()
  const { data, error } = usePoll(url('/api/gov/overview'), 10000)
  const [open, setOpen] = useState(null)
  const el = useRef(null)
  const map = useRef(null)
  const layer = useRef(null)
  const fitted = useRef('')

  useEffect(() => {
    map.current = L.map(el.current, { scrollWheelZoom: false }).setView([41.2, 64.5], 5)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map.current)
    layer.current = L.layerGroup().addTo(map.current)
    return () => { map.current.stop(); map.current.remove(); map.current = null }
  }, [])

  useEffect(() => {
    if (!data || !map.current) return
    layer.current.clearLayers()
    // Bitta viloyat tanlangan bo'lsa xaritada tumanlar, aks holda viloyatlar chiziladi
    const pts = data.regions.filter((r) => r.lat != null)
    const marks = pts.length === 1 ? pts[0].districts : pts
    marks.forEach((r) => {
      const box = document.createElement('div')
      const title = document.createElement('strong'); title.textContent = r.name; box.appendChild(title)
      ;[['kpiFarmers', r.farmers], ['kpiAlerts', r.alerts], ['kpiDiagnoses', r.diagnoses]].forEach(([k, v]) => {
        const row = document.createElement('div'); row.textContent = `${t(`rOverview.${k}`)}: ${v}`; box.appendChild(row)
      })
      L.circleMarker([r.lat, r.lon], { radius: Math.min(30, 9 + Math.sqrt(r.farmers) * 2), color: '#fff', weight: 2, fillColor: tone(r), fillOpacity: 0.8 })
        .bindPopup(box).on('click', () => pts.length > 1 && setOpen(r.id)).addTo(layer.current)
    })
    const all = data.regions.flatMap((r) => (pts.length === 1 ? r.districts : [r])).filter((p) => p.lat != null)
    if (fitted.current !== qs && all.length) {
      fitted.current = qs
      map.current.fitBounds(L.latLngBounds(all.map((r) => [r.lat, r.lon])), { padding: [24, 24], animate: false, maxZoom: 9 })
    }
  }, [data, t, qs])

  const kpi = data?.kpi
  const cards = [['kpiFarmers', kpi?.farmers, Users, ''], ['kpiArea', kpi?.area_ha, Ruler, ` ${t('rOverview.ha')}`], ['kpiActive', kpi?.active, Activity, ''],
    ['kpiAlerts', kpi?.alerts, BellRing, ''], ['kpiDiagnoses', kpi?.diagnoses, Leaf, '']]

  return (
    <div className="space-y-6">
      <h1 className="flex items-center gap-2 text-2xl"><MapIcon className="text-brand" />{t('gov.overview.title')}</h1>
      <ErrorNote text={error} />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        {cards.map(([k, v, Icon, unit]) => (
          <div key={k} className={`card flex flex-col gap-2 !p-4 last:col-span-2 lg:last:col-span-1 ${k === 'kpiAlerts' && v > 0 ? 'ring-1 ring-bad/40' : ''}`}>
            <span className="icon-chip h-10 w-10"><Icon size={20} /></span>
            <p className="text-2xl font-bold">{v == null ? '–' : <CountUp to={v} suffix={unit} group />}</p>
            <p className="text-xs text-muted">{t(`rOverview.${k}`)}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="card min-w-0 space-y-3 !p-3 xl:col-span-2">
          <div className="map-box h-[44vh] min-h-72 overflow-hidden rounded-xl bg-ink/5" ref={el} />
          <p className="flex flex-wrap items-center gap-4 px-2 text-xs text-muted">
            {[['#D64545', 'legendAlert'], ['#E8A317', 'legendRed'], ['#22A06B', 'legendOk']].map(([c, k]) => <span key={k} className="flex items-center gap-1.5"><i className="h-3 w-3 rounded-full" style={{ background: c }} />{t(`rOverview.${k}`)}</span>)}
          </p>
        </div>

        <div className="card min-w-0">
          <h2 className="text-lg">{t('rOverview.recent')}</h2>
          {!data ? <Skeleton className="mt-4 h-40" /> : data.recent_alerts.length === 0 ? <Empty icon={BellRing} text={t('rOverview.noAlerts')} /> : (
            <ul className="mt-3 divide-y divide-ink/5 text-sm">
              {data.recent_alerts.map((a) => (
                <li key={a.id} className="space-y-1 py-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="min-w-0 truncate font-semibold">{a.district} · {a.region}</span>
                    <Badge tone={LEVEL[a.level] || 'muted'}>{a.disease || a.level}</Badge>
                  </div>
                  <p className="line-clamp-2 text-xs text-muted">{a.message}</p>
                  <p className="text-[11px] text-muted">{dateTime(a.created_at)}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="card min-w-0">
        <h2 className="text-lg">{t('gov.overview.ranking')}</h2>
        {!data ? <Skeleton className="mt-4 h-40" /> : data.ranking.length === 0 ? <Empty icon={Users} text={t('gov.noData')} /> : (
          <ol className="mt-3 grid grid-cols-[minmax(0,1fr)] gap-x-8 divide-y divide-ink/5 text-sm md:grid-cols-2 md:divide-y-0">
            {data.ranking.slice(0, 10).map((r, i) => (
              <li key={`${r.kind}${r.id}`} className="flex items-center gap-3 border-ink/5 py-2 md:border-b">
                <b className="w-5 text-right text-muted">{i + 1}</b>
                <span className="min-w-0 flex-1"><span className="block truncate font-semibold">{r.name}</span>{r.region && <span className="block truncate text-xs text-muted">{r.region}</span>}</span>
                <span className="h-2 w-14 shrink-0 overflow-hidden rounded-full bg-ink/10 sm:w-20"><i className="block h-full rounded-full bg-primary" style={{ width: `${r.active_pct}%` }} /></span>
                <b className="w-10 shrink-0 text-right">{r.active_pct}%</b>
              </li>
            ))}
          </ol>
        )}
        <p className="mt-3 text-xs text-muted">{t('gov.overview.rankNote')}</p>
      </div>

      <div className="card min-w-0 !p-0">
        <h2 className="px-6 pt-6 text-lg">{t('rOverview.regions')}</h2>
        {!data ? <Skeleton className="m-6 h-48" /> : (
          <div className="overflow-x-auto">
            <table className="mt-3 w-full min-w-[34rem] text-left text-sm">
              <thead className="text-xs text-muted">
                <tr><th className="px-6 py-2 font-semibold">{t('rOverview.region')}</th>
                  {['kpiFarmers', 'kpiArea', 'kpiActive', 'kpiDiagnoses', 'kpiAlerts'].map((k) => <th key={k} className="px-3 py-2 text-right font-semibold">{t(`rOverview.${k}`)}</th>)}</tr>
              </thead>
              <tbody>
                {data.regions.map((r) => {
                  const on = open === r.id
                  return (
                    <Fragment key={r.id}>
                      <tr className="cursor-pointer border-t border-ink/5 hover:bg-primary-light/40" onClick={() => setOpen(on ? null : r.id)}>
                        <td className="px-6 py-3 font-semibold">
                          <button className="flex items-center gap-2 text-left" aria-expanded={on} aria-label={r.name}>
                            {on ? <ChevronDown size={16} /> : <ChevronRight size={16} />}{r.name}
                          </button>
                        </td>
                        <td className="px-3 py-3 text-right">{num(r.farmers)}</td><td className="px-3 py-3 text-right">{num(r.area_ha)}</td>
                        <td className="px-3 py-3 text-right">{num(r.active)}</td><td className="px-3 py-3 text-right">{num(r.diagnoses)}</td>
                        <td className="px-3 py-3 text-right">{r.alerts > 0 ? <Badge tone="bad">{r.alerts}</Badge> : 0}</td>
                      </tr>
                      {on && r.districts.map((d) => (
                        <tr key={d.id} className="bg-ink/[0.03] text-muted">
                          <td className="py-2 pl-14 pr-3">{d.name}</td>
                          <td className="px-3 py-2 text-right">{num(d.farmers)}</td><td className="px-3 py-2 text-right">{num(d.area_ha)}</td>
                          <td className="px-3 py-2 text-right">{num(d.active)}</td><td className="px-3 py-2 text-right">{num(d.diagnoses)}</td>
                          <td className="px-3 py-2 text-right">{d.alerts > 0 ? <Badge tone="bad">{d.alerts}</Badge> : 0}</td>
                        </tr>
                      ))}
                    </Fragment>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
