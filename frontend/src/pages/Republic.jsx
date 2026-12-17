import { Droplets } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import RepublicWater from './republic/Water'

/** Respublika paneli (REPUBLIC roli). Hozircha bitta bo'lim: Suv. Boshqa bo'limlar keyin qo'shiladi. */
export default function Republic() {
  const { t } = useTranslation()
  return (
    <PanelLayout items={[{ id: 'water', label: t('nav.rWater'), icon: Droplets }]} active="water" onSelect={() => {}} wide>
      <RepublicWater />
    </PanelLayout>
  )
}
