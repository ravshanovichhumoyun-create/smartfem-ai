import { ClipboardList, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { usePoll } from '../hooks'
import { tr } from '../i18n'
import { useTheme } from '../theme'
import CountUp from '../components/CountUp'
import { DemoNote, Empty, ErrorNote, Skeleton } from '../components/ui'

/** "So'rovnoma natijalari": javob foizi, ekinlar bo'yicha maydon grafigi, xavf ogohlantirishi.
 * Tuman va Respublika uchun umumiy (path farq qiladi); respublikada tumanlar jadvali ham chiqadi. */
export default function SurveyResults({ path }) {
  const { t } = useTranslation()
  const { dark } = useTheme()
  const { data, error } = usePoll(path)
  const rows = data?.crops.map((c) => ({ ...c, name: tr('crop', c.crop) })) || []
  const tick = dark ? '#96AA9D' : '#6B7570'
  const tip = { contentStyle: { background: dark ? '#102017' : '#fff', border: `1px solid ${dark ? '#ffffff1a' : '#00000010'}`, borderRadius: 12, color: dark ? '#E8F0EA' : '#1C2421' }, itemStyle: { color: dark ? '#E8F0EA' : '#1C2421' } }

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-bold">{t('survey.resultsTitle')}</h2>
      <DemoNote />
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-64" /> : (
        <>
          {data.risk && (
            <div className="flex items-start gap-3 rounded-2xl bg-warn/15 p-4 text-sm">
              <TriangleAlert className="mt-0.5 shrink-0 text-warn" size={18} />
              <p className="font-semibold">{t('survey.risk', { crop: tr('crop', data.risk.crop), times: data.risk.ratio, share: data.risk.share_pct })}</p>
            </div>
          )}
          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="card !p-4"><p className="text-2xl font-bold"><CountUp to={data.answered_pct} />%</p><p className="text-xs text-muted">{t('survey.answered')}</p></div>
            <div className="card !p-4"><p className="text-2xl font-bold">{data.answered}<span className="text-base font-normal text-muted"> / {data.farmers}</span></p><p className="text-xs text-muted">{t('survey.farmers')}</p></div>
            <div className="card !p-4"><p className="text-2xl font-bold">{data.total_ha}</p><p className="text-xs text-muted">{t('survey.totalHa')}</p></div>
          </div>
          <div className="card">
            <h3 className="text-base">{t('survey.plannedByCrop')}</h3>
            {rows.length === 0 ? <Empty icon={ClipboardList} text={t('survey.empty')} /> : (
              <div className="mt-4 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rows} margin={{ left: -12, right: 8 }}>
                    <CartesianGrid vertical={false} stroke={dark ? '#ffffff1a' : '#00000010'} />
                    <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} interval={0} />
                    <YAxis tickLine={false} axisLine={false} fontSize={12} tick={{ fill: tick }} />
                    <Tooltip cursor={{ fill: dark ? '#ffffff10' : '#00000008' }} formatter={(v) => [`${v} ${t('common.ga')}`, t('survey.planned')]} {...tip} />
                    <Bar animationDuration={900} animationEasing="ease-out" dataKey="planned_ha" fill={dark ? '#6ED39C' : '#1F7A4D'} radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
          {data.districts?.length > 0 && (
            <div className="card">
              <h3 className="text-base">{t('survey.byDistrict')}</h3>
              <ul className="mt-3 divide-y divide-ink/5 text-sm">
                {data.districts.map((d) => (
                  <li key={d.district} className="flex items-center justify-between gap-3 py-2.5">
                    <span className="font-semibold">{d.district}</span>
                    <span className="text-muted">{d.answered} / {d.farmers} · <b className="text-text">{d.answered_pct}%</b></span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  )
}
