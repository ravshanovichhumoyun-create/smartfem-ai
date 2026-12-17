import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Wallet } from 'lucide-react'
import { usePoll } from '../../hooks'
import Reveal from '../../components/Reveal'
import { Skeleton, Empty, ErrorNote } from '../../components/ui'
import { money, monthLabel } from '../../format'

/** Shaxsiy moliya: oylar bo'yicha xarajat/daromad grafigi. Bu ma'lumot faqat fermerga ko'rinadi. */
export default function Expenses({ id }) {
  const { data, error } = usePoll(`/api/farmers/${id}/finance?months=6`)
  const rows = data?.months.map((m) => ({ ...m, name: monthLabel(m.month) }))
  const empty = data && data.total.expense_uzs === 0 && data.total.income_uzs === 0

  return (
    <div className="space-y-6">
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
        </>
      )}
    </div>
  )
}
