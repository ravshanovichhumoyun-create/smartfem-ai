import { useState } from 'react'
import { Package, ShoppingBag, TrendingUp } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import TabView from '../components/TabView'
import { usePoll } from '../hooks'
import Products from './shop/Products'
import Orders from './shop/Orders'
import Demand from './shop/Demand'

/** Do'kon paneli (SHOP roli). Fermer shaxsi hech qayerda ko'rinmaydi. */
export default function Shop() {
  const { t } = useTranslation()
  const [tab, setTab] = useState('orders')
  const summary = usePoll('/api/shop/summary')
  const items = [
    { id: 'orders', key: 'sOrders', icon: ShoppingBag, badge: summary.data?.new_orders },
    { id: 'products', key: 'sProducts', icon: Package },
    { id: 'demand', key: 'sDemand', icon: TrendingUp },
  ].map((i) => ({ ...i, label: t(`nav.${i.key}`) }))
  const views = { orders: <Orders />, products: <Products />, demand: <Demand /> }
  return (
    <PanelLayout ns="shop" items={items} active={tab} onSelect={setTab}>
      <TabView id={tab}>{views[tab]}</TabView>
    </PanelLayout>
  )
}
