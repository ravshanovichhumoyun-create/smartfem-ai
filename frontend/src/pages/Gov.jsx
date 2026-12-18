import { Building2, ClipboardList, Droplets, FileText, Landmark, LayoutDashboard, Megaphone, Sprout, Stethoscope, Store, TriangleAlert, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import TabView from '../components/TabView'
import Bell from '../components/Bell'
import { GovScopeProvider, useGov } from '../gov/GovScope'
import { useAuth } from '../auth'
import Overview from './gov/Overview'
import Alerts from './gov/Alerts'
import Diagnoses from './gov/Diagnoses'
import Crops from './gov/Crops'
import Water from './gov/Water'
import Subsidies from './gov/Subsidies'
import Reports from './gov/Reports'
import Farmers from './gov/Farmers'
import Shops from './gov/Shops'
import Directives from './directives/Directives'
import SurveyResults from './SurveyResults'

/** Hudud filtri: Respublikada Viloyat + Tuman, Viloyat panelida faqat Tuman. URL da saqlanadi. */
function ScopeBar() {
  const { t } = useTranslation()
  const { options, regionId, districtId, districts, setRegion, setDistrict, isRegion, qs } = useGov()
  return (
    <div className="mb-5 flex flex-wrap items-center gap-3 rounded-2xl border border-primary/15 bg-surface/80 p-3">
      <Building2 size={18} className="text-brand" />
      {!isRegion && (
        <select className="input !w-auto min-w-40" value={regionId} onChange={(e) => setRegion(e.target.value)} aria-label={t('gov.region')}>
          <option value="">{t('gov.allRegions')}</option>
          {options?.regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
      )}
      <select className="input !w-auto min-w-40" value={districtId} onChange={(e) => setDistrict(e.target.value)} aria-label={t('gov.district')}>
        <option value="">{t('gov.allDistricts')}</option>
        {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
      </select>
      {qs && <button className="text-sm font-semibold text-brand underline" onClick={() => setRegion('')}>{t('gov.reset')}</button>}
    </div>
  )
}

const ITEMS = [
  ['overview', 'gOverview', LayoutDashboard], ['alerts', 'gAlerts', TriangleAlert], ['diagnoses', 'gDiagnoses', Stethoscope],
  ['crops', 'gCrops', Sprout], ['water', 'gWater', Droplets], ['survey', 'gSurvey', ClipboardList], ['subsidy', 'gSubsidy', Landmark],
  ['reports', 'gReports', FileText], ['farmers', 'gFarmers', Users], ['shops', 'gShops', Store], ['directives', 'gDirectives', Megaphone],
]

function Panel() {
  const { t } = useTranslation()
  const { tab, setTab, url } = useGov()
  const views = {
    overview: <Overview />, alerts: <Alerts />, diagnoses: <Diagnoses />, crops: <Crops />, water: <Water />,
    survey: <SurveyResults path={url('/api/gov/survey')} />, subsidy: <Subsidies />, reports: <Reports />, farmers: <Farmers />,
    shops: <Shops />, directives: <Directives />,
  }
  const items = ITEMS.map(([id, key, icon]) => ({ id, icon, label: t(`nav.${key}`) }))
  const active = views[tab] ? tab : 'overview'
  return (
    <PanelLayout ns="gov" items={items} active={active} onSelect={setTab} wide mobilePrimary={['overview', 'alerts', 'directives', 'farmers']}
      bell={<Bell onClick={() => setTab('directives')} />}>
      <ScopeBar />
      <TabView id={active}>{views[active]}</TabView>
    </PanelLayout>
  )
}

/** Viloyat (REGION) va Respublika (REPUBLIC) paneli: bitta sahifa, rolga qarab filtr va ma'lumot doirasi o'zgaradi. */
export default function Gov() {
  const { auth } = useAuth()
  return <GovScopeProvider key={auth?.role}><Panel /></GovScopeProvider>
}
