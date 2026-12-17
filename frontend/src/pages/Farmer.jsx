import { useState } from 'react'
import { Camera, ClipboardList, FileText, Gift, Home, UserRound, Users, Wallet } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import Reveal from '../components/Reveal'
import { useAuth } from '../auth'
import Today from './farmer/Today'
import Works from './farmer/Works'
import Expenses from './farmer/Expenses'
import Diagnoses from './farmer/Diagnoses'
import Partners from './farmer/Partners'
import Reports from './farmer/Reports'
import Workers from './farmer/Workers'
import Profile from './farmer/Profile'

const ITEMS = [
  { id: 'today', key: 'today', icon: Home },
  { id: 'works', key: 'works', icon: ClipboardList },
  { id: 'money', key: 'money', icon: Wallet },
  { id: 'staff', key: 'staff', icon: Users },
  { id: 'doctor', key: 'doctor', icon: Camera },
  { id: 'deals', key: 'deals', icon: Gift },
  { id: 'report', key: 'report', icon: FileText },
]

/** Fermer paneli. Har bir bo'lim o'z ma'lumotini 5 soniyada yangilaydi. */
export default function Farmer() {
  const { t } = useTranslation()
  const { auth } = useAuth()
  const [tab, setTab] = useState('today')
  const id = auth.farmer_id
  const views = {
    today: <Today id={id} onOpen={setTab} />, works: <Works id={id} />, money: <Expenses id={id} />, staff: <Workers id={id} />,
    doctor: <Diagnoses id={id} />, deals: <Partners id={id} />, report: <Reports id={id} />, profile: <Profile />,
  }
  return (
    <PanelLayout items={ITEMS.map((i) => ({ ...i, label: t(`nav.${i.key}`) }))}
      footerItems={[{ id: 'profile', label: t('nav.profile'), icon: UserRound }]}
      active={tab} onSelect={setTab} onProfile={() => setTab('profile')}>
      <Reveal key={tab} inView={false}>{views[tab]}</Reveal>
    </PanelLayout>
  )
}
