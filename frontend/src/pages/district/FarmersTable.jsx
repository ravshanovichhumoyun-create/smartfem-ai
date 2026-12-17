import { useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, Search, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { Empty, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime } from '../../format'

const DOT = { green: '🟢', yellow: '🟡', red: '🔴' }
const RANK = { red: 0, yellow: 1, green: 2 }
const SORTS = {
  name: (a, b) => a.full_name.localeCompare(b.full_name),
  area: (a, b) => a.total_area_ha - b.total_area_ha,
  status: (a, b) => RANK[a.status] - RANK[b.status],
  last: (a, b) => (a.last_activity || '').localeCompare(b.last_activity || ''),
}

/** Fermerlar jadvali: qidiruv, saralash, holat (🟢🟡🔴). Moliya va xodim ma'lumoti yo'q. */
export default function FarmersTable() {
  const { t } = useTranslation()
  const { data, error } = usePoll('/api/district/farmers')
  const [q, setQ] = useState('')
  const [sort, setSort] = useState({ key: 'status', dir: 1 })

  const rows = useMemo(() => {
    const needle = q.trim().toLowerCase()
    const list = (data || []).filter((f) => !needle || `${f.full_name} ${f.farm_name || ''}`.toLowerCase().includes(needle))
    return list.sort((a, b) => SORTS[sort.key](a, b) * sort.dir)
  }, [data, q, sort])

  const head = (key, label, cls = '') => (
    <th className={`px-3 py-2 font-semibold ${cls}`}>
      <button onClick={() => setSort((s) => ({ key, dir: s.key === key ? -s.dir : 1 }))} className="inline-flex items-center gap-1">
        {label}{sort.key === key && (sort.dir === 1 ? <ArrowUp size={12} /> : <ArrowDown size={12} />)}
      </button>
    </th>
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg">{t('district.farmers')}{data && <span className="ml-2 text-sm font-normal text-muted">{rows.length}</span>}</h2>
        <div className="relative w-full sm:w-72">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
          <input className="input !pl-9" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('district.search')} aria-label={t('district.search')} />
        </div>
      </div>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-64" /> : (
        <div className="card overflow-x-auto !p-2">
          {rows.length === 0 ? <Empty icon={Users} text={t('district.noFarmers')} /> : (
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="text-xs text-muted">
                <tr>{head('name', t('district.colName'))}{head('status', t('district.colStatus'))}<th className="px-3 py-2 font-semibold">{t('district.colCrops')}</th>
                  {head('area', t('district.colArea'))}{head('last', t('district.colLast'))}</tr>
              </thead>
              <tbody className="divide-y divide-ink/5">
                {rows.map((f) => (
                  <tr key={f.id}>
                    <td className="px-3 py-3"><p className="font-semibold">{f.full_name}</p><p className="text-xs text-muted">{f.farm_name}</p></td>
                    <td className="whitespace-nowrap px-3 py-3">{DOT[f.status]} {t(`district.${f.status}`)}</td>
                    <td className="px-3 py-3 text-muted">{f.crops.map((c) => tr('crop', c)).join(', ')}</td>
                    <td className="whitespace-nowrap px-3 py-3">{f.total_area_ha} {t('common.ga')}</td>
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
