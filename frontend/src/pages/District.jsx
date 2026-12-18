import { useState } from 'react'
import { FileText, LayoutDashboard, Map as MapIcon, Droplets, Landmark, ClipboardList, Megaphone, ScrollText, Sprout, Stethoscope, TriangleAlert, UserRound, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import TabView from '../components/TabView'
import { usePoll } from '../hooks'
import Overview from './district/Overview'
import FarmersTable from './district/FarmersTable'
import Alerts from './district/Alerts'
import Crops from './district/Crops'
import Agronomist from './district/Agronomist'
import FieldMap from './district/FieldMap'
import DistrictReports from './district/DistrictReports'
import Messages from './district/Messages'
import StaffProfile from './district/StaffProfile'
import DistrictWater from './district/Water'
import Broadcast from './district/Broadcast'
import SubsidyApplications from './district/SubsidyApplications'
import SurveyResults from './SurveyResults'
import Directives from './directives/Directives'
import Bell from '../components/Bell'
import FarmerCard from './district/FarmerCard'

/** Tuman paneli (DISTRICT roli). Har bir bo'lim o'z ma'lumotini 5 soniyada yangilaydi.
 * Xabar yuborish oynasi va fermer kartochkasi shu yerda: istalgan bo'limdan ochiladi. */
export default function District() {
  const { t } = useTranslation()
  const [tab, setTab] = useState('overview')
  const [bc, setBc] = useState(null) // null: yopiq, obyekt: ochiq (boshlang'ich auditoriya va matn)
  const [cardId, setCardId] = useState(null)
  const summary = usePoll('/api/district/summary')
  const s = summary.data
  const unread = usePoll('/api/directives/unread-count').data

  const items = [
    { id: 'overview', key: 'dOverview', icon: LayoutDashboard },
    { id: 'farmers', key: 'dFarmers', icon: Users },
    { id: 'alerts', key: 'dAlerts', icon: TriangleAlert, badge: s?.open_alerts },
    { id: 'agro', key: 'dAgro', icon: Stethoscope, badge: s?.agronomist_pending },
    { id: 'water', key: 'dWater', icon: Droplets },
    { id: 'crops', key: 'dCrops', icon: Sprout },
    { id: 'map', key: 'dMap', icon: MapIcon },
    { id: 'reports', key: 'dReports', icon: FileText },
    { id: 'survey', key: 'dSurvey', icon: ClipboardList },
    { id: 'subsidy', key: 'dSubsidy', icon: Landmark },
    { id: 'directives', key: 'dDirectives', icon: ScrollText, badge: unread?.new },
    { id: 'messages', key: 'dMessages', icon: Megaphone },
  ].map((i) => ({ ...i, label: t(`nav.${i.key}`) }))

  const go = { go: setTab, notify: (o = {}) => setBc(o), card: setCardId }
  const views = {
    overview: <Overview summary={summary} {...go} />, farmers: <FarmersTable {...go} />, alerts: <Alerts {...go} />,
    agro: <Agronomist />, water: <DistrictWater {...go} />, crops: <Crops {...go} />, map: <FieldMap {...go} />, reports: <DistrictReports />,
    survey: <SurveyResults path="/api/district/survey" />, subsidy: <SubsidyApplications />,
    directives: <Directives />, messages: <Messages {...go} />, profile: <StaffProfile />,
  }
  return (
    <PanelLayout ns="district" items={items} footerItems={[{ id: 'profile', label: t('nav.profile'), icon: UserRound }]}
      active={tab} onSelect={setTab} onProfile={() => setTab('profile')} wide bell={<Bell onClick={() => setTab('directives')} />}>
      <TabView id={tab}>{views[tab]}</TabView>
      {bc && <Broadcast initial={bc} onClose={() => setBc(null)} onDone={() => setTab('messages')} />}
      {cardId && <FarmerCard id={cardId} onClose={() => setCardId(null)} notify={go.notify} />}
    </PanelLayout>
  )
}
