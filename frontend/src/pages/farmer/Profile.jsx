import { useEffect, useState } from 'react'
import { Check, Globe, MapPin, Monitor, Moon, Pencil, Phone, Plus, Send, Sprout, Sun, Trash2, Building2, Bell } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api, BOT_URL } from '../../api'
import { useAuth } from '../../auth'
import { usePoll } from '../../hooks'
import { LANGS, setLanguage, tr } from '../../i18n'
import { useTheme } from '../../theme'
import FormModal, { Row } from '../../components/FormModal'
import Reveal from '../../components/Reveal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

const STAGES = ['ekishga tayyorgarlik', "o'sish", 'gullash', 'hosil pishishi']
const CROPS = ['paxta', "bug'doy", 'piyoz', 'sabzi', 'pomidor', 'kartoshka', 'bodring', 'uzum', 'olma']

/** Profil: shaxsiy ma'lumot, dalalar va sozlamalar (til, rejim, ertalabki xabar). Hammasi bazaga yoziladi. */
export default function Profile() {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/farmers/me')
  return (
    <div className="space-y-6">
      <h1 className="text-2xl">{t('profile.title')}</h1>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-56" /> : <PersonalCard p={data} onSaved={reload} />}
      {!data ? <Skeleton className="h-48" /> : <FieldsCard p={data} onChanged={reload} />}
      <SettingsCard p={data} onChanged={reload} />
    </div>
  )
}

/** Bir qator: ikonka + yorliq + qiymat. */
function Item({ icon: Icon, label, children }) {
  return (
    <div className="flex items-start gap-3 text-sm">
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-primary-light text-brand"><Icon size={17} /></span>
      <div className="min-w-0"><p className="text-xs text-muted">{label}</p><div className="break-words font-semibold">{children}</div></div>
    </div>
  )
}

/** Shaxsiy ma'lumot kartasi + tahrirlash oynasi. */
function PersonalCard({ p, onSaved }) {
  const { t } = useTranslation()
  const [editing, setEditing] = useState(false)
  return (
    <Reveal inView={false} className="card space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="truncate text-xl">{p.full_name}</h2>
          <p className="text-sm text-muted">{tr('producer', p.producer_type)}</p>
        </div>
        <button className="btn-ghost" onClick={() => setEditing(true)}><Pencil size={16} />{t('profile.editBtn')}</button>
      </div>
      <div className="grid gap-5 sm:grid-cols-2">
        <Item icon={Phone} label={t('profile.phone')}>{p.phone}</Item>
        <Item icon={Building2} label={t('profile.farm')}>{p.farm_name || '–'}</Item>
        <Item icon={MapPin} label={`${t('profile.region')} / ${t('profile.district')}`}>{p.region.name}, {p.district.name}</Item>
        <Item icon={Send} label={t('profile.telegram')}>
          <span className="flex flex-wrap items-center gap-2">
            <Badge tone={p.telegram_linked ? 'ok' : 'warn'}>{p.telegram_linked ? t('profile.linked') : t('profile.notLinked')}</Badge>
            {!p.telegram_linked && <a href={BOT_URL} target="_blank" rel="noreferrer" className="text-sm font-semibold text-brand">{t('profile.connect')}</a>}
          </span>
        </Item>
      </div>
      {editing && <ProfileForm p={p} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); onSaved() }} />}
    </Reveal>
  )
}

/** Ism, xo'jalik nomi va tumanni tahrirlash (telefon o'zgarmaydi). */
function ProfileForm({ p, onClose, onSaved }) {
  const { t } = useTranslation()
  const { reloadMe } = useAuth()
  const [f, setF] = useState({ full_name: p.full_name, farm_name: p.farm_name || '', region_id: String(p.region.id), district_id: String(p.district.id) })
  const [regions, setRegions] = useState([])
  const [districts, setDistricts] = useState([])
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { api.get('/api/regions').then(setRegions).catch((e) => setErr(e.message)) }, [])
  useEffect(() => {
    api.get(`/api/districts?region_id=${f.region_id}`).then(setDistricts).catch((e) => setErr(e.message))
  }, [f.region_id])

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    try {
      await api.patch('/api/farmers/me', { full_name: f.full_name, farm_name: f.farm_name.trim() || null, district_id: Number(f.district_id) })
      reloadMe(); onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={t('profile.editTitle')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Row label={t('profile.fullName')}><input className="input" required minLength={2} maxLength={150} value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} /></Row>
        <Row label={t('profile.farm')}><input className="input" maxLength={150} value={f.farm_name} onChange={(e) => setF({ ...f, farm_name: e.target.value })} /></Row>
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label={t('profile.region')}>
            <select className="input" required value={f.region_id} onChange={(e) => setF({ ...f, region_id: e.target.value, district_id: '' })}>
              {regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </Row>
          <Row label={t('profile.district')}>
            <select className="input" required value={f.district_id} onChange={(e) => setF({ ...f, district_id: e.target.value })}>
              <option value="" disabled>{t('common.choose')}</option>
              {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </Row>
        </div>
        <p className="text-xs text-muted">{t('profile.phoneNote')}</p>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy || !f.district_id}>{t('common.save')}</button>
      </form>
    </FormModal>
  )
}

/** Dalalar: ro'yxat, qo'shish, tahrirlash, o'chirish. */
function FieldsCard({ p, onChanged }) {
  const { t } = useTranslation()
  const [modal, setModal] = useState(null) // { kind: 'edit', field? } | { kind: 'delete', field }
  const close = () => setModal(null)
  const saved = () => { close(); onChanged() }
  return (
    <Reveal inView={false} className="card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="text-lg">{t('profile.fieldsTitle')}</h2>{p.fields.length > 0 && <p className="text-sm text-muted">{t('profile.total', { area: p.total_area_ha })}</p>}</div>
        <button className="btn-primary" onClick={() => setModal({ kind: 'edit' })}><Plus size={16} />{t('profile.addField')}</button>
      </div>
      {p.fields.length === 0 ? <Empty icon={Sprout} text={t('profile.noFields')} /> : (
        <ul className="mt-4 divide-y divide-ink/5">
          {p.fields.map((f) => (
            <li key={f.id} className="flex items-center justify-between gap-3 py-3 text-sm">
              <div className="min-w-0">
                <p className="truncate font-semibold">{f.name} · {tr('crop', f.crop)}</p>
                <p className="text-muted">{f.area_ha} {t('common.ga')}{f.stage ? ` · ${tr('stage', f.stage)}` : ''}</p>
              </div>
              <div className="flex shrink-0 gap-1">
                <button className="rounded-lg p-2 text-muted hover:bg-ink/5" aria-label={t('common.edit')} onClick={() => setModal({ kind: 'edit', field: f })}><Pencil size={16} /></button>
                <button className="rounded-lg p-2 text-bad hover:bg-bad/10" aria-label={t('common.delete')} onClick={() => setModal({ kind: 'delete', field: f })}><Trash2 size={16} /></button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {modal?.kind === 'edit' && <FieldForm field={modal.field} nextNumber={p.fields.length + 1} onClose={close} onSaved={saved} />}
      {modal?.kind === 'delete' && <FieldDelete field={modal.field} onClose={close} onSaved={saved} />}
    </Reveal>
  )
}

/** Dala qo'shish / tahrirlash. */
function FieldForm({ field, nextNumber, onClose, onSaved }) {
  const { t } = useTranslation()
  const [f, setF] = useState({
    name: field?.name || `${nextNumber}-dala`, crop: field ? tr('crop', field.crop) : '', area_ha: field?.area_ha ?? '', stage: field?.stage || '',
  })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    // Ro'yxatdagi ekin tanlansa asl (kalit) nomi yoziladi, o'zi yozgan bo'lsa shundayligicha
    const crop = CROPS.find((c) => tr('crop', c).toLowerCase() === f.crop.trim().toLowerCase()) || f.crop.trim()
    const body = { name: f.name, crop, area_ha: Number(f.area_ha), stage: f.stage || null }
    try {
      if (field) await api.patch(`/api/farmers/me/fields/${field.id}`, body)
      else await api.post('/api/farmers/me/fields', body)
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }

  return (
    <FormModal title={field ? t('profile.editField') : t('profile.newField')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Row label={t('profile.fieldName')}><input className="input" required maxLength={100} value={f.name} onChange={set('name')} /></Row>
          <Row label={t('profile.crop')}>
            <input className="input" list="crops" required minLength={2} maxLength={50} value={f.crop} onChange={set('crop')} />
            <datalist id="crops">{CROPS.map((c) => <option key={c} value={tr('crop', c)} />)}</datalist>
          </Row>
          <Row label={t('profile.areaHa')}><input type="number" inputMode="decimal" min="0.01" step="any" required className="input" value={f.area_ha} onChange={set('area_ha')} /></Row>
          <Row label={t('profile.stage')}>
            <select className="input" value={f.stage} onChange={set('stage')}>
              <option value="">{t('profile.noStage')}</option>
              {STAGES.map((s) => <option key={s} value={s}>{tr('stage', s)}</option>)}
            </select>
          </Row>
        </div>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy}>{t('common.save')}</button>
      </form>
    </FormModal>
  )
}

/** Dalani o'chirishni tasdiqlash. */
function FieldDelete({ field, onClose, onSaved }) {
  const { t } = useTranslation()
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  async function remove() {
    setErr(''); setBusy(true)
    try { await api.del(`/api/farmers/me/fields/${field.id}`); onSaved() } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <FormModal title={t('profile.deleteTitle')} onClose={onClose}>
      <p className="text-sm text-muted">{t('profile.deleteText', { name: field.name })}</p>
      <div className="mt-4"><ErrorNote text={err} /></div>
      <div className="mt-5 flex gap-3">
        <button className="btn-ghost flex-1" onClick={onClose}>{t('common.cancel')}</button>
        <button className="btn flex-1 bg-bad text-white" disabled={busy} onClick={remove}>{t('common.delete')}</button>
      </div>
    </FormModal>
  )
}

/** Bir nechta variantdan tanlash tugmalari (til, rejim). */
function Segmented({ label, icon: Icon, value, options, onChange }) {
  return (
    <div>
      <p className="mb-2 flex items-center gap-2 text-sm font-semibold"><Icon size={16} className="text-brand" />{label}</p>
      <div role="radiogroup" aria-label={label} className="grid gap-1 rounded-xl bg-ink/5 p-1 text-sm font-semibold" style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` }}>
        {options.map((o) => (
          <button key={o.value} role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)}
            className={`flex items-center justify-center gap-1.5 rounded-lg px-2 py-2 transition ${value === o.value ? 'bg-surface text-text shadow-sm' : 'text-muted hover:text-text'}`}>
            {o.icon && <o.icon size={15} className="hidden shrink-0 sm:block" />}<span className="break-words text-center leading-tight">{o.label}</span>
          </button>
        ))}
      </div>
    </div>
  )
}

/** Sozlamalar: til va rejim brauzerda saqlanadi, ertalabki xabar bazada (PATCH /api/farmers/me). */
function SettingsCard({ p, onChanged }) {
  const { t, i18n } = useTranslation()
  const { mode, setMode } = useTheme()
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function toggleMorning() {
    setErr(''); setBusy(true)
    try { await api.patch('/api/farmers/me', { morning_enabled: !p.morning_enabled }); onChanged() } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  return (
    <Reveal inView={false} className="card space-y-6">
      <h2 className="text-lg">{t('settings.title')}</h2>
      <Segmented label={t('settings.language')} icon={Globe} value={i18n.resolvedLanguage} onChange={setLanguage}
        options={LANGS.map((l) => ({ value: l.code, label: l.label }))} />
      <Segmented label={t('settings.theme')} icon={Moon} value={mode} onChange={setMode}
        options={[{ value: 'light', label: t('settings.light'), icon: Sun }, { value: 'dark', label: t('settings.dark'), icon: Moon }, { value: 'system', label: t('settings.system'), icon: Monitor }]} />
      <div>
        <div className="flex items-center justify-between gap-4">
          <div className="min-w-0">
            <p className="flex items-center gap-2 text-sm font-semibold"><Bell size={16} className="text-brand" />{t('settings.morning')}</p>
            <p className="mt-1 text-sm text-muted">{t('settings.morningText')}</p>
          </div>
          <button role="switch" aria-checked={!!p?.morning_enabled} aria-label={t('settings.morning')} disabled={!p || busy} onClick={toggleMorning}
            className={`relative h-7 w-12 shrink-0 rounded-full transition-colors duration-200 disabled:opacity-50 motion-reduce:transition-none ${p?.morning_enabled ? 'bg-primary' : 'bg-ink/20'}`}>
            <span className={`absolute left-0.5 top-0.5 grid h-6 w-6 place-items-center rounded-full bg-white shadow transition-transform duration-200 motion-reduce:transition-none ${p?.morning_enabled ? 'translate-x-5' : ''}`}>
              {p?.morning_enabled && <Check size={13} className="text-primary" />}
            </span>
          </button>
        </div>
        {p && !p.telegram_linked && <p className="mt-2 text-xs text-warn">{t('settings.morningNeedsBot')}</p>}
        <div className="mt-3"><ErrorNote text={err} /></div>
      </div>
    </Reveal>
  )
}
