import { useState } from 'react'
import { Camera, ClipboardList, Droplets, FileText, Gift, Home, Landmark, Megaphone, Pill, UserRound, Users, Wallet } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import TabView from '../components/TabView'
import { useAuth } from '../auth'
import Today from './farmer/Today'
import Irrigation from './farmer/Irrigation'
import Works from './farmer/Works'
import Expenses from './farmer/Expenses'
import Diagnoses from './farmer/Diagnoses'
import Subsidies from './farmer/Subsidies'
import Partners from './farmer/Partners'
import Shop from './farmer/Shop'
import Reports from './farmer/Reports'
import Workers from './farmer/Workers'
import Profile from './farmer/Profile'
import FarmerDirectives from './farmer/Directives'
import Assistant from '../components/assistant/Assistant'

// Menyu guruhlari: Asosiy, Moliya, Bozor, Hisobot
const ITEMS = [
  { id: 'today', key: 'today', icon: Home, group: 'main' },
  { id: 'water', key: 'water', icon: Droplets, group: 'main' },
  { id: 'doctor', key: 'doctor', icon: Camera, group: 'main' },
  { id: 'works', key: 'works', icon: ClipboardList, group: 'main' },
  { id: 'money', key: 'money', icon: Wallet, group: 'money' },
  { id: 'staff', key: 'staff', icon: Users, group: 'money' },
  { id: 'subsidy', key: 'subsidy', icon: Landmark, group: 'money' },
  { id: 'shop', key: 'shop', icon: Pill, group: 'market' },
  { id: 'deals', key: 'deals', icon: Gift, group: 'market' },
  { id: 'report', key: 'report', icon: FileText, group: 'report' },
  { id: 'orders', key: 'fDirectives', icon: Megaphone, group: 'report' },
]
const MOBILE = ['today', 'doctor', 'water', 'money'] // telefonda pastki 4 ta; qolgani "Yana" da

/** Fermer paneli. Har bir bo'lim o'z ma'lumotini 5 soniyada yangilaydi. */
export default function Farmer() {
  const { t } = useTranslation()
  const { auth } = useAuth()
  const [tab, setTab] = useState('today')
  const id = auth.farmer_id
  const views = {
    today: <Today id={id} onOpen={setTab} />, water: <Irrigation id={id} />, works: <Works id={id} />, money: <Expenses id={id} />, staff: <Workers id={id} />,
    doctor: <Diagnoses id={id} />, shop: <Shop id={id} />, deals: <Partners id={id} />, subsidy: <Subsidies id={id} />, report: <Reports id={id} />, orders: <FarmerDirectives id={id} />, profile: <Profile />,
  }
  return (
    <PanelLayout items={ITEMS.map((i) => ({ ...i, label: t(`nav.${i.key}`), group: t(`group.${i.group}`) }))} ns="farmer" mobilePrimary={MOBILE}
      footerItems={[{ id: 'profile', label: t('nav.profile'), icon: UserRound }]}
      active={tab} onSelect={setTab} onProfile={() => setTab('profile')}>
      <TabView id={tab}>{views[tab]}</TabView>
      <Assistant farmerId={id} />
    </PanelLayout>
  )
}
