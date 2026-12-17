import { useState } from 'react'
import { FileText, LayoutDashboard, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import Reveal from '../components/Reveal'
import Overview from './district/Overview'
import FarmersTable from './district/FarmersTable'
import DistrictReports from './district/DistrictReports'

const ITEMS = [
  { id: 'overview', key: 'dOverview', icon: LayoutDashboard },
  { id: 'farmers', key: 'dFarmers', icon: Users },
  { id: 'reports', key: 'dReports', icon: FileText },
]

/** Tuman paneli (DISTRICT roli). Har bir bo'lim o'z ma'lumotini 5 soniyada yangilaydi. */
export default function District() {
  const { t } = useTranslation()
  const [tab, setTab] = useState('overview')
  const views = { overview: <Overview />, farmers: <FarmersTable />, reports: <DistrictReports /> }
  return (
    <PanelLayout items={ITEMS.map((i) => ({ ...i, label: t(`nav.${i.key}`) }))} active={tab} onSelect={setTab}>
      <Reveal key={tab} inView={false}>{views[tab]}</Reveal>
    </PanelLayout>
  )
}
