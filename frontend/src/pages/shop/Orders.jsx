import { useState } from 'react'
import { Check, PackageCheck, ShoppingBag } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { dateTime, money } from '../../format'
import Reveal from '../../components/Reveal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

const TONE = { new: 'warn', ready: 'primary', given: 'ok' }

/** Buyurtmalar: yangi -> tayyor -> berildi. Faqat kod, mahsulot va miqdor ko'rinadi. */
export default function Orders() {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/shop/orders')
  const [err, setErr] = useState('')
  const move = async (o, status) => {
    setErr('')
    try { await api.patch(`/api/shop/orders/${o.id}`, { status }, { quiet: true }); reload() } catch (e) { setErr(e.message) }
  }
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-bold">{t('shop.ordersTitle')}</h2>
      <ErrorNote text={err || error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? (
        <div className="card"><Empty icon={ShoppingBag} text={t('shop.noShopOrders')} /></div>
      ) : (
        <ul className="space-y-4">
          {data.map((o) => (
            <Reveal as="li" key={o.id} inView={false} className="card flex flex-wrap items-center justify-between gap-3 !p-5">
              <div className="min-w-0">
                <p className="flex flex-wrap items-center gap-2 font-semibold">{o.code}<Badge tone={TONE[o.status]}>{t(`shop.st.${o.status}`)}</Badge></p>
                <p className="mt-1 text-sm">{o.product_name} × {o.quantity}</p>
                <p className="text-xs text-muted">{dateTime(o.created_at)} · {money(o.total_uzs)}</p>
              </div>
              {o.status === 'new' && <button className="btn-primary" onClick={() => move(o, 'ready')}><Check size={16} />{t('shop.markReady')}</button>}
              {o.status === 'ready' && <button className="btn-primary" onClick={() => move(o, 'given')}><PackageCheck size={16} />{t('shop.markGiven')}</button>}
            </Reveal>
          ))}
        </ul>
      )}
    </div>
  )
}
