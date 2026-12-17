import { useState } from 'react'
import { ShoppingBag } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../auth'
import { money } from '../format'
import OrderModal from './OrderModal'
import { Badge } from './ui'

/** Diagnozga mos mahsulotlar: do'kon nomi, narx, chegirma, "Buyurtma berish". Taklifni platforma ko'rsatadi. */
export default function ProductOffers({ offers }) {
  const { t } = useTranslation()
  const { auth } = useAuth()
  const [pick, setPick] = useState(null)
  if (!offers?.length || !auth?.farmer_id) return null
  return (
    <div className="space-y-2">
      <p className="font-semibold">{t('shop.offers')}</p>
      {offers.map((o) => (
        <div key={o.product_id} className="flex items-center justify-between gap-3 rounded-xl bg-primary-light p-3">
          <div className="min-w-0">
            <p className="truncate font-semibold">{o.name}</p>
            <p className="truncate text-xs text-muted">{o.shop_name}</p>
            <p className="mt-0.5 flex flex-wrap items-center gap-2 text-sm">
              <b>{money(o.final_price_uzs)}</b>/{o.unit}
              {o.discount_percent > 0 && <Badge tone="ok">-{o.discount_percent}%</Badge>}
            </p>
          </div>
          <button className="btn-primary shrink-0 !px-3" onClick={() => setPick({ id: o.product_id, name: o.name, shop_name: o.shop_name, final_price_uzs: o.final_price_uzs, unit: o.unit })}>
            <ShoppingBag size={16} />{t('shop.order')}
          </button>
        </div>
      ))}
      {pick && <OrderModal farmerId={auth.farmer_id} product={pick} onClose={() => setPick(null)} />}
    </div>
  )
}
