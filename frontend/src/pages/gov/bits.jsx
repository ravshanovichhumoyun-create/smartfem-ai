import { useTranslation } from 'react-i18next'
import CountUp from '../../components/CountUp'
import { Empty, ErrorNote, Skeleton } from '../../components/ui'

const num = (n) => Math.round(n || 0).toLocaleString('ru-RU')
export { num }

/** Sarlavha + ixtiyoriy o'ng tomon (tugma). */
export function Head({ icon: Icon, title, children }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="flex items-center gap-2 text-2xl"><Icon className="text-brand" />{title}</h1>
      {children}
    </div>
  )
}

/** Raqamli kartalar qatori: items = [[label, value, Icon, suffix, tone]]. */
export function Stats({ items, loading }) {
  return (
    <div className={`grid grid-cols-2 gap-4 ${items.length > 4 ? 'lg:grid-cols-5' : 'lg:grid-cols-4'}`}>
      {items.map(([label, value, Icon, suffix = '', tone]) => (
        <div key={label} className={`card flex flex-col gap-2 !p-4 ${tone === 'bad' && value > 0 ? 'ring-1 ring-bad/40' : ''}`}>
          <span className="icon-chip h-10 w-10"><Icon size={20} /></span>
          <p className="text-2xl font-bold">{loading || value == null ? '–' : <CountUp to={value} suffix={suffix} group />}</p>
          <p className="text-xs text-muted">{label}</p>
        </div>
      ))}
    </div>
  )
}

/** Hududlar jadvali: cols = [[kalit, sarlavha, render?]]. Bo'sh/yuklanish/xato holatlari bilan. */
export function UnitTable({ title, data, cols, error, emptyIcon }) {
  const { t } = useTranslation()
  const rows = data?.units
  return (
    <div className="card min-w-0 !p-0">
      <h2 className="px-6 pt-6 text-lg">{title}</h2>
      <div className="px-6"><ErrorNote text={error} /></div>
      {!rows ? <Skeleton className="m-6 h-40" /> : rows.length === 0 ? <Empty icon={emptyIcon} text={t('gov.noData')} /> : (
        <div className="overflow-x-auto">
          <table className="mt-3 w-full min-w-[30rem] text-left text-sm">
            <thead className="text-xs text-muted"><tr>
              <th className="px-6 py-2 font-semibold">{t('gov.unit')}</th>
              {cols.map(([k, label]) => <th key={k} className="px-3 py-2 text-right font-semibold">{label}</th>)}
            </tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={`${r.kind}${r.id}`} className="border-t border-ink/5">
                  <td className="px-6 py-2.5 font-semibold">{r.name}{r.region && <span className="block text-xs font-normal text-muted">{r.region}</span>}</td>
                  {cols.map(([k, , render]) => <td key={k} className="px-3 py-2.5 text-right">{render ? render(r[k], r) : num(r[k])}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

/** Gorizontal foiz chizig'i. */
export function Bar({ pct, tone = 'primary' }) {
  const color = { primary: 'bg-primary', bad: 'bg-bad', warn: 'bg-warn', ok: 'bg-ok' }[tone]
  return <div className="h-2 w-full overflow-hidden rounded-full bg-ink/10"><div className={`h-full rounded-full ${color} transition-[width] duration-500`} style={{ width: `${Math.min(100, Math.max(0, pct))}%` }} /></div>
}
