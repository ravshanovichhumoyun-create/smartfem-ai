import { useState } from 'react'
import { Pill, ShoppingBag } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { money, dateTime } from '../../format'
import Reveal from '../../components/Reveal'
import OrderModal from '../../components/OrderModal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

const KINDS = ['dori', "o'g'it", "urug'"]
const CROPS = ['paxta', "bug'doy", 'piyoz', 'sabzi', 'pomidor', 'kartoshka', 'bodring', 'uzum', 'olma']
const ST_TONE = { new: 'warn', ready: 'primary', given: 'ok' }

/** Fermer: yaqin do'konlar mahsulotlari (filtr), buyurtma berish va buyurtmalar holati. */
export default function Shop({ id }) {
  const { t } = useTranslation()
  const [kind, setKind] = useState('')
  const [crop, setCrop] = useState('')
  const [pick, setPick] = useState(null)
  const qs = new URLSearchParams({ ...(kind && { kind }), ...(crop && { crop }) }).toString()
  const products = usePoll(`/api/farmers/${id}/shop/products${qs ? `?${qs}` : ''}`, 15000)
  const orders = usePoll(`/api/farmers/${id}/shop/orders`)

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-bold">{t('shop.title')}</h2>
      <ErrorNote text={products.error} />

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block"><span className="label">{t('shop.kind')}</span>
          <select className="input" value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">{t('shop.all')}</option>{KINDS.map((k) => <option key={k} value={k}>{tr('category', k)}</option>)}
          </select></label>
        <label className="block"><span className="label">{t('shop.crop')}</span>
          <select className="input" value={crop} onChange={(e) => setCrop(e.target.value)}>
            <option value="">{t('shop.all')}</option>{CROPS.map((c) => <option key={c} value={c}>{tr('crop', c)}</option>)}
          </select></label>
      </div>

      {!products.data ? <Skeleton className="h-40" /> : products.data.length === 0 ? (
        <div className="card"><Empty icon={Pill} text={t('shop.empty')} action={(kind || crop) ? { label: t('shop.all'), onClick: () => { setKind(''); setCrop('') } } : undefined} /></div>
      ) : (
        <div className="grid gap-6 sm:grid-cols-2">
          {products.data.map((p, i) => (
            <Reveal key={p.id} delay={Math.min(i, 5) * 0.04} inView={false} className="card flex flex-col">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0"><p className="font-bold">{p.name}</p>
                  <p className="text-sm text-muted">{p.shop_name}{p.same_district ? ` · ${t('shop.sameDistrict')}` : ` · ${p.district_name}`}</p></div>
                {p.discount_percent > 0 && <Badge tone="ok">-{p.discount_percent}%</Badge>}
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
                <Badge tone="primary">{tr('category', p.kind)}</Badge>
                <span className="text-muted">{t('shop.inStock', { n: p.stock, unit: p.unit })}</span>
              </div>
              {p.targets && <p className="mt-2 text-xs text-muted">{t('shop.forTargets', { t: p.targets.split(',').map((x) => tr('disease', x.trim())).join(', ') })}</p>}
              <div className="mt-4 flex items-end justify-between gap-3">
                <p className="text-lg font-bold">{money(p.final_price_uzs)}<span className="text-xs font-normal text-muted"> / {p.unit}</span>
                  {p.discount_percent > 0 && <span className="ml-2 text-xs font-normal text-muted line-through">{money(p.price_uzs)}</span>}</p>
                <button className="btn-primary" onClick={() => setPick(p)}><ShoppingBag size={16} />{t('shop.order')}</button>
              </div>
            </Reveal>
          ))}
        </div>
      )}

      <h3 className="pt-2 text-base font-bold">{t('shop.myOrders')}</h3>
      {!orders.data ? <Skeleton className="h-24" /> : orders.data.length === 0 ? (
        <div className="card"><Empty icon={ShoppingBag} text={t('shop.noOrders')} /></div>
      ) : (
        <ul className="space-y-3">
          {orders.data.map((o) => (
            <li key={o.id} className="card flex flex-wrap items-center justify-between gap-3 !p-4">
              <div className="min-w-0">
                <p className="font-semibold">{o.product_name} × {o.quantity}</p>
                <p className="text-sm text-muted">{o.shop_name} · {t('shop.code')}: <b className="text-text">{o.code}</b> · {dateTime(o.created_at)}</p>
              </div>
              <div className="text-right"><p className="font-bold">{money(o.unit_price_uzs * o.quantity)}</p><Badge tone={ST_TONE[o.status]}>{t(`shop.st.${o.status}`)}</Badge></div>
            </li>
          ))}
        </ul>
      )}
      {pick && <OrderModal farmerId={id} product={pick} onClose={() => setPick(null)} onDone={() => { orders.reload(); products.reload() }} />}
    </div>
  )
}
