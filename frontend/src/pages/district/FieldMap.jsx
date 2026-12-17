import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { MapPin } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { ErrorNote } from '../../components/ui'

const RED = '#D64545'
const GREEN = '#22A06B'

/** Popup: foydalanuvchi matni DOM orqali qo'yiladi (innerHTML emas), shuning uchun XSS yo'q. */
function popup(p, card, label) {
  const box = document.createElement('div')
  const line = (text, bold) => { const el = document.createElement(bold ? 'strong' : 'div'); el.textContent = text; box.appendChild(el); if (bold) box.appendChild(document.createElement('br')) }
  line(`${p.farmer_name}`, true)
  line(`${p.name} · ${tr('crop', p.crop)} · ${p.area_ha} ${label.ga}`)
  if (p.disease) { const d = document.createElement('div'); d.style.color = RED; d.style.fontWeight = '600'; d.textContent = tr('disease', p.disease); box.appendChild(d) }
  const link = document.createElement('a')
  link.textContent = label.open; link.href = '#'; link.style.cssText = 'color:#1F7A4D;font-weight:600;display:inline-block;margin-top:6px'
  link.onclick = (e) => { e.preventDefault(); card(p.farmer_id) }
  box.appendChild(link)
  return box
}

/** Xarita (Leaflet + OpenStreetMap): fermer dalalari nuqta, kasallik bor joylar qizil. */
export default function FieldMap({ card }) {
  const { t } = useTranslation()
  const { data, error } = usePoll('/api/district/map', 30000)
  const el = useRef(null)
  const map = useRef(null)
  const layer = useRef(null)
  const fitted = useRef(false)
  const sig = useRef('')

  useEffect(() => {
    map.current = L.map(el.current, { scrollWheelZoom: true }).setView([41.39, 69.47], 11)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map.current)
    layer.current = L.layerGroup().addTo(map.current)
    return () => { map.current.remove(); map.current = null }
  }, [])

  useEffect(() => {
    const next = data ? JSON.stringify(data.points) + t('common.ga') : ''
    if (!data || !map.current || next === sig.current) return // o'zgarmagan bo'lsa nuqtalar qayta chizilmaydi (ochiq oyna yopilmasin)
    sig.current = next
    layer.current.clearLayers()
    const label = { ga: t('common.ga'), open: t('dp.openCard') }
    data.points.forEach((p) => {
      const sick = !!p.disease
      L.circleMarker([p.lat, p.lon], { radius: sick ? 9 : 7, color: '#fff', weight: 2, fillColor: sick ? RED : GREEN, fillOpacity: 0.95 })
        .bindPopup(() => popup(p, card, label)).addTo(layer.current)
    })
    if (!fitted.current) {
      fitted.current = true
      if (data.points.length) map.current.fitBounds(L.latLngBounds(data.points.map((p) => [p.lat, p.lon])), { padding: [30, 30], maxZoom: 13 })
      else map.current.setView(data.center, 11)
    }
  }, [data, t, card])

  const sick = data?.points.filter((p) => p.disease).length ?? 0
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 text-lg"><MapPin size={20} className="text-brand" />{t('nav.dMap')}</h2>
        <p className="flex flex-wrap items-center gap-4 text-sm text-muted">
          <span className="flex items-center gap-1.5"><i className="h-3 w-3 rounded-full" style={{ background: GREEN }} />{t('dp.mapOk')}</span>
          <span className="flex items-center gap-1.5"><i className="h-3 w-3 rounded-full" style={{ background: RED }} />{t('dp.mapSick')} ({sick})</span>
        </p>
      </div>
      <ErrorNote text={error} />
      <div ref={el} className="map-box h-[60vh] min-h-80 overflow-hidden rounded-2xl bg-ink/5 shadow-sm" />
    </div>
  )
}
