import { useState } from 'react'
import { ClipboardList, Droplets } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import TabView from '../components/TabView'
import RepublicWater from './republic/Water'
import SurveyResults from './SurveyResults'

/** Respublika paneli (REPUBLIC roli): Suv va So'rovnoma natijalari. */
export default function Republic() {
  const { t } = useTranslation()
  const [tab, setTab] = useState('water')
  const items = [
    { id: 'water', label: t('nav.rWater'), icon: Droplets },
    { id: 'survey', label: t('nav.rSurvey'), icon: ClipboardList },
  ]
  return (
    <PanelLayout ns="republic" items={items} active={tab} onSelect={setTab} wide>
      <TabView id={tab}>{tab === 'water' ? <RepublicWater /> : <SurveyResults path="/api/republic/survey" />}</TabView>
    </PanelLayout>
  )
}
