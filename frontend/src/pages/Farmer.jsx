import { useState } from 'react'
import { Camera, ClipboardList, Droplets, FileText, Gift, Home, Landmark, Pill, UserRound, Users, Wallet } from 'lucide-react'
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
import Assistant from '../components/assistant/Assistant'

const ITEMS = [
  { id: 'today', key: 'today', icon: Home },
  { id: 'water', key: 'water', icon: Droplets },
  { id: 'works', key: 'works', icon: ClipboardList },
  { id: 'money', key: 'money', icon: Wallet },
  { id: 'staff', key: 'staff', icon: Users },
  { id: 'doctor', key: 'doctor', icon: Camera },
  { id: 'shop', key: 'shop', icon: Pill },
  { id: 'deals', key: 'deals', icon: Gift },
  { id: 'subsidy', key: 'subsidy', icon: Landmark },
  { id: 'report', key: 'report', icon: FileText },
]

/** Fermer paneli. Har bir bo'lim o'z ma'lumotini 5 soniyada yangilaydi. */
export default function Farmer() {
  const { t } = useTranslation()
  const { auth } = useAuth()
  const [tab, setTab] = useState('today')
  const id = auth.farmer_id
  const views = {
    today: <Today id={id} onOpen={setTab} />, water: <Irrigation id={id} />, works: <Works id={id} />, money: <Expenses id={id} />, staff: <Workers id={id} />,
    doctor: <Diagnoses id={id} />, shop: <Shop id={id} />, deals: <Partners id={id} />, subsidy: <Subsidies id={id} />, report: <Reports id={id} />, profile: <Profile />,
  }
  return (
    <PanelLayout items={ITEMS.map((i) => ({ ...i, label: t(`nav.${i.key}`) }))}
      footerItems={[{ id: 'profile', label: t('nav.profile'), icon: UserRound }]}
      active={tab} onSelect={setTab} onProfile={() => setTab('profile')}>
      <TabView id={tab}>{views[tab]}</TabView>
      <Assistant farmerId={id} />
    </PanelLayout>
  )
}
