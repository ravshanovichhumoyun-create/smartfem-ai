import { useEffect, useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'

const AUDIENCES = ['all', 'crop', 'alerted', 'inactive', 'manual']

/** Tuman: fermerlar auditoriyasi (xabar yuborishdagi kabi: hammasi / ekin / ogohlantirish / nofaol / qo'lda).
 * onChange(target, preview): target — backend'ga ketadigan auditoriya, preview — {total, linked, unlinked}. */
export default function AudiencePicker({ onChange }) {
  const { t } = useTranslation()
  const [audience, setAudience] = useState('all')
  const [crop, setCrop] = useState('')
  const [ids, setIds] = useState([])
  const [farmers, setFarmers] = useState([])
  const [crops, setCrops] = useState([])
  const [q, setQ] = useState('')
  const [preview, setPreview] = useState(null)

  useEffect(() => {
    api.get('/api/district/farmers').then(setFarmers).catch(() => {})
    api.get('/api/district/crops').then((d) => { setCrops(d.items.map((i) => i.crop)); setCrop((c) => c || d.items[0]?.crop || '') }).catch(() => {})
  }, [])

  const target = useMemo(() => ({ audience, ...(audience === 'crop' && { crop }), ...(audience === 'manual' && { farmer_ids: ids }) }), [audience, crop, ids])
  useEffect(() => {
    if ((audience === 'manual' && !ids.length) || (audience === 'crop' && !crop)) { setPreview({ total: 0, linked: 0, unlinked: 0 }); return undefined }
    let alive = true
    const timer = setTimeout(() => api.post('/api/district/broadcast/preview', target, { quiet: true }).then((p) => alive && setPreview(p)).catch(() => {}), 250)
    return () => { alive = false; clearTimeout(timer) }
  }, [target, audience, ids.length, crop])
  useEffect(() => { onChange(target, preview) }, [target, preview]) // eslint-disable-line react-hooks/exhaustive-deps

  const shown = farmers.filter((f) => `${f.full_name} ${f.farm_name || ''}`.toLowerCase().includes(q.trim().toLowerCase()))
  const toggle = (id) => setIds((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]))
  return (
    <div className="space-y-3">
      <span className="label">{t('dp.toWhom')}</span>
      <div role="radiogroup" className="flex flex-wrap gap-2">
        {AUDIENCES.map((a) => (
          <button type="button" key={a} role="radio" aria-checked={audience === a} onClick={() => setAudience(a)}
            className={`rounded-full border px-3 py-1.5 text-sm font-semibold transition ${audience === a ? 'border-primary bg-primary-light text-brand' : 'border-ink/10 text-muted hover:text-text'}`}>{t(`dp.aud_${a}`)}</button>
        ))}
      </div>
      {audience === 'crop' && (
        <select className="input" value={crop} onChange={(e) => setCrop(e.target.value)} aria-label={t('dp.crop')}>{crops.map((c) => <option key={c} value={c}>{tr('crop', c)}</option>)}</select>
      )}
      {audience === 'manual' && (
        <div className="space-y-2">
          <div className="relative"><Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input className="input !pl-9" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('district.search')} aria-label={t('district.search')} /></div>
          <ul className="max-h-40 divide-y divide-ink/5 overflow-y-auto rounded-xl border border-ink/10 text-sm">
            {shown.map((f) => (
              <li key={f.id}><label className="flex cursor-pointer items-center gap-3 px-3 py-2 hover:bg-ink/5">
                <input type="checkbox" className="h-4 w-4 accent-primary" checked={ids.includes(f.id)} onChange={() => toggle(f.id)} />
                <span className="min-w-0 flex-1 truncate">{f.full_name}</span>{!f.telegram_linked && <span className="text-xs text-warn">{t('dp.noTg')}</span>}
              </label></li>
            ))}
          </ul>
        </div>
      )}
      <p className={`rounded-xl px-4 py-2 text-sm font-semibold ${preview && preview.total > 0 ? 'bg-primary-light text-brand' : 'bg-warn/15 text-warn'}`} aria-live="polite">
        {preview ? t('dir.audCount', { total: preview.total, linked: preview.linked }) : '…'}
      </p>
    </div>
  )
}
