import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Bug, Sprout, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { tr } from '../../i18n'
import { useTheme } from '../../theme'
import { Badge, Empty, Skeleton } from '../../components/ui'

/** Grafik ranglari (yorug'/qorong'i rejimga mos). */
function useChart() {
  const { dark } = useTheme()
  return {
    grid: dark ? '#ffffff1a' : '#00000010', cursor: dark ? '#ffffff10' : '#00000008', tick: dark ? '#96AA9D' : '#6B7570',
    bar: dark ? '#6ED39C' : '#1F7A4D', warn: '#E8A317',
    tip: { contentStyle: { background: dark ? '#102017' : '#fff', border: `1px solid ${dark ? '#ffffff1a' : '#00000010'}`, borderRadius: 12, color: dark ? '#E8F0EA' : '#1C2421' },
      itemStyle: { color: dark ? '#E8F0EA' : '#1C2421' }, labelStyle: { color: dark ? '#96AA9D' : '#6B7570' } },
  }
}

/** Ekinlar: tuman maydoni (grafik) va respublika balansi (>=85% — ortiqcha, sariq belgi). */
export function CropsChart({ crops }) {
  const { t } = useTranslation()
  const c = useChart()
  const rows = crops.data?.items.map((i) => ({ ...i, name: tr('crop', i.crop) }))
  return (
    <div className="card">
      <h2 className="text-lg">{t('district.crops')}</h2>
      {!rows ? <Skeleton className="mt-4 h-64" /> : rows.length === 0 ? <Empty icon={Sprout} text={t('district.noCrops')} /> : (
        <>
          <div className="mt-4" style={{ height: rows.length * 34 + 30 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={rows} layout="vertical" margin={{ left: 0, right: 12 }}>
                <CartesianGrid horizontal={false} stroke={c.grid} />
                <XAxis type="number" tickLine={false} axisLine={false} fontSize={12} tick={{ fill: c.tick }} />
                <YAxis type="category" dataKey="name" width={80} tickLine={false} axisLine={false} fontSize={12} interval={0} tick={{ fill: c.tick }} />
                <Tooltip cursor={{ fill: c.cursor }} {...c.tip} />
                <Bar animationDuration={900} animationEasing="ease-out" dataKey="area_ha" name={t('district.cropArea')} radius={[0, 6, 6, 0]} barSize={18}>
                  {rows.map((r) => <Cell key={r.crop} fill={r.surplus ? c.warn : c.bar} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ul className="mt-4 divide-y divide-ink/5 text-sm">
            {rows.map((r) => (
              <li key={r.crop} className="flex items-center justify-between gap-3 py-2.5">
                <span className="font-semibold">{r.name}</span>
                <span className="flex flex-wrap items-center justify-end gap-2 text-muted">
                  {r.expected_yield_t != null && <span>{r.expected_yield_t} {t('common.ton')}</span>}
                  {r.balance_pct != null && (
                    <Badge tone={r.surplus ? 'warn' : 'primary'}>
                      {r.surplus && <TriangleAlert size={11} className="mr-1 inline" />}{Math.round(r.balance_pct)}%
                    </Badge>
                  )}
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-muted">{t('district.cropBalance')} · ⚠ ≥ 85% — {t('district.surplus').toLowerCase()}</p>
        </>
      )}
    </div>
  )
}

/** Kasalliklar: oxirgi 14 kunda holatlar soni. */
export function DiseasesChart({ diag }) {
  const { t } = useTranslation()
  const c = useChart()
  const rows = diag.data?.items.map((i) => ({ ...i, name: tr('disease', i.disease) }))
  return (
    <div className="card">
      <h2 className="text-lg">{t('district.diseases')}</h2>
      {!rows ? <Skeleton className="mt-4 h-64" /> : rows.length === 0 ? <Empty icon={Bug} text={t('district.noDiseases')} /> : (
        <div className="mt-4" style={{ height: Math.max(180, rows.length * 48 + 30) }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows} layout="vertical" margin={{ left: 0, right: 12 }}>
              <CartesianGrid horizontal={false} stroke={c.grid} />
              <XAxis type="number" allowDecimals={false} tickLine={false} axisLine={false} fontSize={12} tick={{ fill: c.tick }} />
              <YAxis type="category" dataKey="name" width={96} tickLine={false} axisLine={false} fontSize={12} tick={{ fill: c.tick }} />
              <Tooltip cursor={{ fill: c.cursor }} {...c.tip}
                formatter={(v, _n, p) => [`${v} ${t('district.cases')} · ${p.payload.farmers} ${t('district.farmersWord')}`, '']} />
              <Bar animationDuration={900} animationEasing="ease-out" dataKey="cases" fill={c.bar} radius={[0, 6, 6, 0]} barSize={22} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}
