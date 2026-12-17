import { useState } from 'react'
import { Camera, ClipboardList, FileText, Gift, Home, Users, Wallet } from 'lucide-react'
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

const ITEMS = [
  { id: 'today', label: 'Bugun', icon: Home },
  { id: 'works', label: 'Ishlar', icon: ClipboardList },
  { id: 'money', label: 'Xarajat', icon: Wallet },
  { id: 'staff', label: 'Xodimlar', icon: Users },
  { id: 'doctor', label: 'Diagnoz', icon: Camera },
  { id: 'deals', label: 'Chegirma', icon: Gift },
  { id: 'report', label: 'Hisobot', icon: FileText },
]

/** Fermer paneli. Har bir bo'lim o'z ma'lumotini 5 soniyada yangilaydi. */
export default function Farmer() {
  const { auth } = useAuth()
  const [tab, setTab] = useState('today')
  const id = auth.farmer_id
  const views = {
    today: <Today id={id} onOpen={setTab} />, works: <Works id={id} />, money: <Expenses id={id} />, staff: <Workers id={id} />,
    doctor: <Diagnoses id={id} />, deals: <Partners id={id} />, report: <Reports id={id} />,
  }
  return (
    <PanelLayout items={ITEMS} active={tab} onSelect={setTab}>
      <Reveal key={tab} inView={false}>{views[tab]}</Reveal>
    </PanelLayout>
  )
}
