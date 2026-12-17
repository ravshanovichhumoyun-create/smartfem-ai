import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useState } from 'react'
import { Plus, Wallet } from 'lucide-react'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import { Skeleton, Empty, ErrorNote } from '../../components/ui'
import { dateTime, money, monthLabel } from '../../format'
import ExpenseForm from './ExpenseForm'

/** Shaxsiy moliya: oylar bo'yicha xarajat/daromad grafigi. Bu ma'lumot faqat fermerga ko'rinadi. */
export default function Expenses({ id }) {
  const { data, error, reload } = usePoll(`/api/farmers/${id}/finance?months=6`)
  const [adding, setAdding] = useState(false)
  const rows = data?.months.map((m) => ({ ...m, name: monthLabel(m.month) }))
  const empty = data && data.total.expense_uzs === 0 && data.total.income_uzs === 0

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg">Xarajatlar</h2>
        <button className="btn-primary" onClick={() => setAdding(true)}><Plus size={16} />Xarajat qo'shish</button>
      </div>
      {adding && <ExpenseForm id={id} onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload() }} />}
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-72" /> : (
        <>
          <div className="grid gap-6 sm:grid-cols-3">
            {[['Xarajat', data.total.expense_uzs], ['Daromad', data.total.income_uzs], ['Qoldiq', data.total.balance_uzs]].map(([label, v]) => (
              <Reveal key={label} inView={false} className="card"><p className="text-sm text-muted">{label}</p><p className="mt-1 text-xl font-bold">{money(v)}</p></Reveal>
            ))}
          </div>
          <div className="card">
            <h2 className="text-lg">Oylar bo'yicha</h2>
            {empty ? <Empty icon={Wallet} text="Hali xarajatlar yo'q. Botga ovoz yuboring." /> : (
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rows} margin={{ left: -10, right: 4 }}>
                    <CartesianGrid vertical={false} stroke="#00000010" />
                    <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={12} />
                    <YAxis tickLine={false} axisLine={false} fontSize={12} tickFormatter={(v) => (v >= 1e6 ? `${v / 1e6}M` : v >= 1e3 ? `${v / 1e3}k` : v)} />
                    <Tooltip formatter={(v) => money(v)} cursor={{ fill: '#00000008' }} />
                    <Bar dataKey="expense_uzs" name="Xarajat" fill="#1F7A4D" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="income_uzs" name="Daromad" fill="#9BCDB3" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
          {data.expense_by_category.length > 0 && (
            <div className="card">
              <h2 className="text-lg">Xarajat turlari</h2>
              <ul className="mt-4 space-y-3">
                {data.expense_by_category.map((c) => (
                  <li key={c.category} className="text-sm">
                    <div className="flex justify-between"><span>{c.category}</span><span className="font-semibold">{money(c.amount_uzs)}</span></div>
                    <div className="mt-1 h-1.5 rounded-full bg-black/5"><div className="h-full rounded-full bg-primary" style={{ width: `${(c.amount_uzs / data.expense_by_category[0].amount_uzs) * 100}%` }} /></div>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {data.recent.length > 0 && (
            <div className="card">
              <h2 className="text-lg">Oxirgi yozuvlar</h2>
              <ul className="mt-4 divide-y divide-black/5">
                {data.recent.map((r) => (
                  <li key={r.id} className="flex items-start justify-between gap-3 py-3 text-sm">
                    <div className="min-w-0"><p className="font-semibold">{r.category}</p>
                      <p className="truncate text-muted">{r.note || '–'}</p><p className="mt-1 text-xs text-muted">{dateTime(r.created_at)}</p></div>
                    <span className={`shrink-0 font-semibold ${r.kind === 'income' ? 'text-ok' : ''}`}>{r.kind === 'income' ? '+' : '−'}{money(r.amount_uzs)}</span>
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
