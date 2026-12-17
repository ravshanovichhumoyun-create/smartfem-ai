import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useState } from 'react'
import { Plus, Wallet } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { useTheme } from '../../theme'
import Reveal from '../../components/Reveal'
import CountUp from '../../components/CountUp'
import { Skeleton, Empty, ErrorNote } from '../../components/ui'
import { dateTime, money, monthLabel } from '../../format'
import ExpenseForm from './ExpenseForm'

/** Shaxsiy moliya: oylar bo'yicha xarajat/daromad grafigi. Bu ma'lumot faqat fermerga ko'rinadi. */
export default function Expenses({ id }) {
  const { t } = useTranslation()
  const { dark } = useTheme()
  const chart = { grid: dark ? '#ffffff1a' : '#00000010', cursor: dark ? '#ffffff10' : '#00000008', income: dark ? '#3FBF86' : '#1E8E5A', tick: dark ? '#96AA9D' : '#6B7570' }
  const { data, error, reload } = usePoll(`/api/farmers/${id}/finance?months=6`)
  const [adding, setAdding] = useState(false)
  const rows = data?.months.map((m) => ({ ...m, name: monthLabel(m.month) }))
  const empty = data && data.total.expense_uzs === 0 && data.total.income_uzs === 0

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg">{t('expenses.title')}</h2>
        <button className="btn-primary" onClick={() => setAdding(true)}><Plus size={16} />{t('expenses.add')}</button>
      </div>
      {adding && <ExpenseForm onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload() }} />}
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-72" /> : (
        <>
          <div className="grid gap-6 sm:grid-cols-3">
            {[[t('expenses.expense'), data.total.expense_uzs, 'card-outgo', 'text-outgo'], [t('expenses.income'), data.total.income_uzs, 'card-income', 'text-income'], [t('expenses.balance'), data.total.balance_uzs, 'card-gold', 'text-gold']].map(([label, v, card, color], i) => (
              <Reveal key={label} inView={false} delay={i * 0.08} className={`card ${card}`}><p className="text-sm font-semibold text-muted">{label}</p><p className={`kpi mt-1 !text-2xl sm:!text-3xl ${color}`}><CountUp group to={Math.round(v)} suffix={` ${t('common.som')}`} /></p></Reveal>
            ))}
          </div>
          <div className="card">
            <h2 className="text-lg">{t('expenses.byMonth')}</h2>
            {empty ? <Empty icon={Wallet} text={t('expenses.empty')} action={{ label: t('expenses.add'), icon: Plus, onClick: () => setAdding(true) }} /> : (
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rows} margin={{ left: -10, right: 4 }}>
                    <CartesianGrid vertical={false} stroke={chart.grid} />
                    <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} tick={{ fill: chart.tick }} />
                    <YAxis tickLine={false} axisLine={false} fontSize={12} tick={{ fill: chart.tick }} tickFormatter={(v) => (v >= 1e6 ? `${v / 1e6}M` : v >= 1e3 ? `${v / 1e3}k` : v)} />
                    <Tooltip formatter={(v) => money(v)} cursor={{ fill: chart.cursor }}
                      contentStyle={{ background: dark ? '#102017' : '#fff', border: `1px solid ${chart.grid}`, borderRadius: 12, color: dark ? '#E8F0EA' : '#1C2421' }}
                      itemStyle={{ color: dark ? '#E8F0EA' : '#1C2421' }} labelStyle={{ color: chart.tick }} />
                    <Bar animationDuration={900} animationEasing="ease-out" dataKey="expense_uzs" name={t('expenses.expense')} fill="#A8432E" radius={[6, 6, 0, 0]} />
                    <Bar animationDuration={900} animationEasing="ease-out" dataKey="income_uzs" name={t('expenses.income')} fill={chart.income} radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
          {data.expense_by_category.length > 0 && (
            <div className="card">
              <h2 className="text-lg">{t('expenses.byCategory')}</h2>
              <ul className="mt-4 space-y-3">
                {data.expense_by_category.map((c) => (
                  <li key={c.category} className="text-sm">
                    <div className="flex justify-between"><span>{tr('category', c.category)}</span><span className="font-semibold">{money(c.amount_uzs)}</span></div>
                    <div className="mt-1 h-1.5 rounded-full bg-ink/5"><div className="h-full rounded-full bg-outgo/80" style={{ width: `${(c.amount_uzs / data.expense_by_category[0].amount_uzs) * 100}%` }} /></div>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {data.recent.length > 0 && (
            <div className="card">
              <h2 className="text-lg">{t('expenses.recent')}</h2>
              <ul className="mt-4 divide-y divide-ink/5">
                {data.recent.map((r) => (
                  <li key={r.id} className="flex items-start justify-between gap-3 py-3 text-sm">
                    <div className="min-w-0"><p className="font-semibold">{tr('category', r.category)}</p>
                      <p className="truncate text-muted">{r.note || '–'}</p><p className="mt-1 text-xs text-muted">{dateTime(r.created_at)}</p></div>
                    <span className={`shrink-0 font-semibold ${r.kind === 'income' ? 'text-income' : 'text-outgo'}`}>{r.kind === 'income' ? '+' : '−'}{money(r.amount_uzs)}</span>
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
