import { useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, Megaphone, Phone, Search, Send, Users, UserX } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import i18n, { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime } from '../../format'

const DOT = { green: '🟢', yellow: '🟡', red: '🔴' }
const RANK = { red: 0, yellow: 1, green: 2 }
const SORTS = {
  name: (a, b) => a.full_name.localeCompare(b.full_name),
  area: (a, b) => a.total_area_ha - b.total_area_ha,
  status: (a, b) => RANK[a.status] - RANK[b.status],
  last: (a, b) => (a.last_activity || '').localeCompare(b.last_activity || ''),
}

/** Fermerlar: ikki bo'lim — barchasi (belgilab xabar yuborish) va nofaollar (14 kun). Moliya va xodim ma'lumoti yo'q. */
export default function FarmersTable({ notify, card }) {
  const { t } = useTranslation()
  const [view, setView] = useState('all')
  const inactive = usePoll('/api/district/inactive')
  const count = inactive.data?.length
  return (
    <div className="space-y-6">
      <div role="tablist" className="inline-flex rounded-xl bg-ink/5 p-1 text-sm font-semibold">
        {[['all', t('district.farmers')], ['inactive', `${t('dp.inactive')}${count ? ` (${count})` : ''}`]].map(([id, label]) => (
          <button key={id} role="tab" aria-selected={view === id} onClick={() => setView(id)}
            className={`rounded-lg px-4 py-2 transition ${view === id ? 'bg-surface text-text shadow-sm' : 'text-muted hover:text-text'}`}>{label}</button>
        ))}
      </div>
      {view === 'all' ? <AllFarmers notify={notify} card={card} /> : <Inactive poll={inactive} notify={notify} card={card} />}
    </div>
  )
}

/** Barcha fermerlar: qidiruv, saralash, belgilash va "Tanlanganlarga xabar". */
function AllFarmers({ notify, card }) {
  const { t } = useTranslation()
  const { data, error } = usePoll('/api/district/farmers')
  const [q, setQ] = useState('')
  const [sort, setSort] = useState({ key: 'status', dir: 1 })
  const [picked, setPicked] = useState([])

  const rows = useMemo(() => {
    const needle = q.trim().toLowerCase()
    const list = (data || []).filter((f) => !needle || `${f.full_name} ${f.farm_name || ''}`.toLowerCase().includes(needle))
    return list.sort((a, b) => SORTS[sort.key](a, b) * sort.dir)
  }, [data, q, sort])
  const allOn = rows.length > 0 && rows.every((r) => picked.includes(r.id))
  const toggle = (id) => setPicked((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]))
  const toggleAll = () => setPicked(allOn ? picked.filter((id) => !rows.some((r) => r.id === id)) : [...new Set([...picked, ...rows.map((r) => r.id)])])

  const head = (key, label) => (
    <th className="px-3 py-2 font-semibold">
      <button onClick={() => setSort((s) => ({ key, dir: s.key === key ? -s.dir : 1 }))} className="inline-flex items-center gap-1">
        {label}{sort.key === key && (sort.dir === 1 ? <ArrowUp size={12} /> : <ArrowDown size={12} />)}
      </button>
    </th>
  )

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg">{t('district.farmers')}{data && <span className="ml-2 text-sm font-normal text-muted">{rows.length}</span>}</h2>
        <div className="relative w-full sm:w-72">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
          <input className="input !pl-9" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('district.search')} aria-label={t('district.search')} />
        </div>
      </div>
      <ErrorNote text={error} />
      {picked.length > 0 && (
        <div className="sticky top-16 z-10 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-primary px-4 py-3 text-sm font-semibold text-white shadow-md">
          <span>{t('dp.selected', { n: picked.length })}</span>
          <span className="flex gap-2">
            <button className="rounded-lg px-3 py-1.5 hover:bg-white/10" onClick={() => setPicked([])}>{t('common.cancel')}</button>
            <button className="btn-accent !px-4 !py-1.5" onClick={() => notify({ audience: 'manual', farmer_ids: picked })}><Megaphone size={15} />{t('dp.msgSelected')}</button>
          </span>
        </div>
      )}
      {!data ? <Skeleton className="h-64" /> : (
        <div className="card overflow-x-auto !p-2">
          {rows.length === 0 ? <Empty icon={Users} text={t('district.noFarmers')} /> : (
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="text-xs text-muted">
                <tr>
                  <th className="w-10 px-3 py-2"><input type="checkbox" className="h-4 w-4 accent-primary" checked={allOn} onChange={toggleAll} aria-label={t('dp.selectAll')} /></th>
                  {head('name', t('district.colName'))}{head('status', t('district.colStatus'))}
                  <th className="px-3 py-2 font-semibold">{t('district.colCrops')}</th>{head('area', t('district.colArea'))}
                  <th className="px-3 py-2 font-semibold">Telegram</th>{head('last', t('district.colLast'))}
                </tr>
              </thead>
              <tbody className="divide-y divide-ink/5">
                {rows.map((f) => (
                  <tr key={f.id} className={picked.includes(f.id) ? 'bg-primary-light' : ''}>
                    <td className="px-3 py-3"><input type="checkbox" className="h-4 w-4 accent-primary" checked={picked.includes(f.id)} onChange={() => toggle(f.id)} aria-label={f.full_name} /></td>
                    <td className="px-3 py-3">
                      <button className="text-left" onClick={() => card(f.id)}><p className="font-semibold hover:underline">{f.full_name}</p><p className="text-xs text-muted">{f.farm_name}</p></button>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">{DOT[f.status]} {t(`district.${f.status}`)}</td>
                    <td className="px-3 py-3 text-muted">{f.crops.map((c) => tr('crop', c)).join(', ')}</td>
                    <td className="whitespace-nowrap px-3 py-3">{f.total_area_ha} {t('common.ga')}</td>
                    <td className="px-3 py-3"><Badge tone={f.telegram_linked ? 'ok' : 'muted'}>{f.telegram_linked ? t('profile.linked') : t('profile.notLinked')}</Badge></td>
                    <td className="whitespace-nowrap px-3 py-3 text-muted">{f.last_activity ? dateTime(f.last_activity) : t('district.never')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  )
}

/** 14 kundan beri faol bo'lmagan fermerlar: telefon raqami bilan. */
function Inactive({ poll, notify, card }) {
  const { t } = useTranslation()
  const { data, error } = poll
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg">{t('dp.inactiveTitle')}</h2>
        {data?.length > 0 && <button className="btn-accent" onClick={() => notify({ audience: 'inactive', message: i18n.getFixedT('uz')('dp.inactiveMsg') })}><Megaphone size={16} />{t('dp.msgAllInactive', { n: data.length })}</button>}
      </div>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-48" /> : data.length === 0 ? <div className="card"><Empty icon={UserX} text={t('dp.noInactive')} /></div> : (
        <ul className="card divide-y divide-ink/5 !p-2">
          {data.map((f) => (
            <li key={f.id} className="flex flex-wrap items-center justify-between gap-3 px-3 py-3 text-sm">
              <button className="min-w-0 text-left" onClick={() => card(f.id)}>
                <p className="truncate font-semibold hover:underline">{f.full_name}</p>
                <p className="truncate text-xs text-muted">{f.farm_name}</p>
              </button>
              <div className="flex flex-wrap items-center gap-3">
                <a href={`tel:${f.phone}`} className="inline-flex items-center gap-1.5 font-semibold text-brand"><Phone size={14} />{f.phone}</a>
                <Badge tone="warn">{f.days == null ? t('district.never') : t('dp.daysAgo', { n: f.days })}</Badge>
                <Badge tone={f.telegram_linked ? 'ok' : 'muted'}>{f.telegram_linked ? t('profile.linked') : t('profile.notLinked')}</Badge>
                {f.telegram_linked && <button className="btn-ghost !px-3 !py-1.5" onClick={() => notify({ audience: 'manual', farmer_ids: [f.id] })} aria-label={t('district.send')}><Send size={14} /></button>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
