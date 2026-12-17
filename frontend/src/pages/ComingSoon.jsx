import { Hourglass } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import PanelLayout from '../components/PanelLayout'
import { Empty } from '../components/ui'

/** Tuman va Respublika panellari hozircha "tez orada". title: tarjima kaliti (masalan "panel.district"). */
export default function ComingSoon({ title }) {
  const { t } = useTranslation()
  return (
    <PanelLayout items={[{ id: 'main', label: t(title), icon: Hourglass }]} active="main" onSelect={() => {}}>
      <div className="card">
        <h1 className="text-2xl">{t(title)}</h1>
        <Empty icon={Hourglass} text={t('panel.soon')} />
      </div>
    </PanelLayout>
  )
}
