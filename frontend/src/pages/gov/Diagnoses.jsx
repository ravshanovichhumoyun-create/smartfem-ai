import { Leaf, MapPin, Stethoscope, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Area, AreaChart, Bar as RBar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { tr } from '../../i18n'
import { useTheme } from '../../theme'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { Head, Stats, UnitTable } from './bits'

/** Diagnozlar va kasalliklar statistikasi (oxirgi 14 kun), hudud filtri bo'yicha. */
export default function GovDiagnoses() {
  const { t } = useTranslation()
  const { dark } = useTheme()
  const { url } = useGov()
  const { data, error } = usePoll(url('/api/gov/diagnoses'))
  const tick = dark ? '#96AA9D' : '#6B7570'
  const grid = dark ? '#ffffff1a' : '#00000010'
  const tip = { contentStyle: { background: dark ? '#102017' : '#fff', border: `1px solid ${grid}`, borderRadius: 12, color: dark ? '#E8F0EA' : '#1C2421' }, itemStyle: { color: dark ? '#E8F0EA' : '#1C2421' } }
  const rows = data?.diseases.slice(0, 8).map((d) => ({ ...d, name: tr('disease', d.disease) })) || []
  const trend = data?.trend.map((d) => ({ ...d, day: d.date.slice(8) + '.' + d.date.slice(5, 7) })) || []
  return (
    <div className="space-y-6">
      <Head icon={Stethoscope} title={t('gov.diag.title')} />
      <ErrorNote text={error} />
      <Stats loading={!data} items={[[t('gov.diag.total'), data?.total, Stethoscope], [t('gov.diag.kinds'), data?.diseases.length, Leaf],
        [t('gov.diag.high'), data?.severity.high, TriangleAlert, '', 'bad'], [t('gov.diag.pending'), data?.agronomist_pending, Stethoscope]]} />
      <div className="grid gap-6 xl:grid-cols-2">
        <div className="card min-w-0">
          <h2 className="text-lg">{t('gov.diag.byDisease')}</h2>
          {!data ? <Skeleton className="mt-4 h-64" /> : rows.length === 0 ? <Empty icon={Leaf} text={t('gov.diag.none')} /> : (
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={rows} layout="vertical" margin={{ left: 10, right: 10 }}>
                  <CartesianGrid horizontal={false} stroke={grid} />
                  <XAxis type="number" allowDecimals={false} tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} />
                  <YAxis type="category" dataKey="name" width={110} tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} />
                  <Tooltip cursor={{ fill: dark ? '#ffffff10' : '#00000008' }} formatter={(v) => [v, t('gov.diag.cases')]} {...tip} />
                  <RBar dataKey="cases" fill={dark ? '#6ED39C' : '#1F7A4D'} radius={[0, 6, 6, 0]} animationDuration={800} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
        <div className="card min-w-0">
          <h2 className="text-lg">{t('gov.diag.trend')}</h2>
          {!data ? <Skeleton className="mt-4 h-64" /> : (
            <div className="mt-4 h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trend} margin={{ left: -16, right: 8 }}>
                  <CartesianGrid vertical={false} stroke={grid} />
                  <XAxis dataKey="day" tickLine={false} axisLine={false} fontSize={11} tick={{ fill: tick }} interval={1} />
                  <YAxis allowDecimals={false} tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} />
                  <Tooltip formatter={(v) => [v, t('gov.diag.cases')]} {...tip} />
                  <Area type="monotone" dataKey="cases" stroke="#1F7A4D" fill="#1F7A4D" fillOpacity={0.18} animationDuration={800} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
      <div className="card">
        <h2 className="text-lg">{t('gov.diag.byCrop')}</h2>
        {!data ? <Skeleton className="mt-4 h-16" /> : data.crops.length === 0 ? <Empty icon={Leaf} text={t('gov.diag.none')} /> : (
          <div className="mt-3 flex flex-wrap gap-2">{data.crops.map((c) => <Badge key={c.crop} tone="primary">{tr('crop', c.crop)} · {c.cases}</Badge>)}</div>
        )}
      </div>
      <UnitTable title={t('gov.byUnit')} data={data} emptyIcon={MapPin} cols={[['cases', t('gov.diag.cases')]]} />
    </div>
  )
}
