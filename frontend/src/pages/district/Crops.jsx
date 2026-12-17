import { Megaphone, Sprout } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { useTheme } from '../../theme'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

/** Ekinlar va hosil: reja va haqiqiy maydon, hosil prognozi, ortiqcha/tanqislik xavfi (respublika balansi bo'yicha). */
export default function Crops({ notify }) {
  const { t } = useTranslation()
  const { dark } = useTheme()
  const { data, error } = usePoll('/api/district/crops')
  const rows = data?.items.map((i) => ({ ...i, name: tr('crop', i.crop) })) || []
  const tick = dark ? '#96AA9D' : '#6B7570'
  const tip = { contentStyle: { background: dark ? '#102017' : '#fff', border: `1px solid ${dark ? '#ffffff1a' : '#00000010'}`, borderRadius: 12, color: dark ? '#E8F0EA' : '#1C2421' }, itemStyle: { color: dark ? '#E8F0EA' : '#1C2421' } }
  const totalYield = rows.reduce((n, r) => n + (r.expected_yield_t || 0), 0)
  const risky = rows.filter((r) => r.surplus || r.shortage)

  return (
    <div className="space-y-6">
      <h2 className="text-lg">{t('dp.cropsTitle')}{data && <span className="ml-2 text-sm font-normal text-muted">{data.season_year}</span>}</h2>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-64" /> : rows.length === 0 ? <div className="card"><Empty icon={Sprout} text={t('district.noCrops')} /></div> : (
        <>
          <div className="grid grid-cols-3 gap-4 text-center">
            {[[t('dp.yieldTotal'), `${Math.round(totalYield)} ${t('common.ton')}`], [t('dp.surplusN'), rows.filter((r) => r.surplus).length], [t('dp.shortageN'), rows.filter((r) => r.shortage).length]].map(([k, v]) => (
              <div key={k} className="card !p-4"><p className="text-2xl font-bold">{v}</p><p className="text-xs text-muted">{k}</p></div>
            ))}
          </div>
          <div className="card">
            <h3 className="text-base">{t('dp.planVsFact')}</h3>
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={rows} margin={{ left: -12, right: 8 }}>
                  <CartesianGrid vertical={false} stroke={dark ? '#ffffff1a' : '#00000010'} />
                  <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} interval={0} />
                  <YAxis tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} />
                  <Tooltip cursor={{ fill: dark ? '#ffffff10' : '#00000008' }} {...tip} />
                  <Legend wrapperStyle={{ fontSize: 12, color: tick }} />
                  <Bar animationDuration={900} animationEasing="ease-out" dataKey="planned_ha" name={t('dp.planned')} fill={dark ? '#6ED39C' : '#1F7A4D'} radius={[6, 6, 0, 0]} />
                  <Bar animationDuration={900} animationEasing="ease-out" dataKey="area_ha" name={t('dp.fact')} fill="#E8A93B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="card overflow-x-auto !p-2">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead className="text-xs text-muted"><tr>
                {['crops', 'planned', 'fact', 'done', 'yield', 'balance', 'risk'].map((k) => <th key={k} className="px-3 py-2 font-semibold">{t(`dp.col_${k}`)}</th>)}<th />
              </tr></thead>
              <tbody className="divide-y divide-ink/5">
                {rows.map((r) => (
                  <tr key={r.crop}>
                    <td className="px-3 py-3 font-semibold">{r.name}</td>
                    <td className="px-3 py-3">{r.planned_ha}</td>
                    <td className="px-3 py-3">{r.area_ha}</td>
                    <td className="px-3 py-3">{r.fact_pct != null ? `${Math.round(r.fact_pct)}%` : '–'}</td>
                    <td className="px-3 py-3">{r.expected_yield_t != null ? `${r.expected_yield_t} ${t('common.ton')}` : '–'}</td>
                    <td className="px-3 py-3">{r.balance_pct != null ? `${Math.round(r.balance_pct)}%` : '–'}</td>
                    <td className="px-3 py-3">{r.surplus ? <Badge tone="warn">⚠ {t('district.surplus')}</Badge> : r.shortage ? <Badge tone="bad">{t('dp.shortage')}</Badge> : <Badge tone="ok">{t('dp.normal')}</Badge>}</td>
                    <td className="px-3 py-3 text-right">
                      <button className="btn-ghost !px-3 !py-1.5" onClick={() => notify({ audience: 'crop', crop: r.crop })} aria-label={t('district.notify')} title={t('district.notify')}><Megaphone size={14} /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {risky.length > 0 && <p className="text-xs text-muted">{t('dp.riskNote')}</p>}
        </>
      )}
    </div>
  )
}
