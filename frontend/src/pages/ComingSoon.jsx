import { Hourglass } from 'lucide-react'
import PanelLayout from '../components/PanelLayout'
import { Empty } from '../components/ui'

/** Tuman va Respublika panellari hozircha "tez orada". */
export default function ComingSoon({ title }) {
  return (
    <PanelLayout items={[{ id: 'main', label: title, icon: Hourglass }]} active="main" onSelect={() => {}}>
      <div className="card">
        <h1 className="text-2xl">{title}</h1>
        <Empty icon={Hourglass} text="Tez orada." />
      </div>
    </PanelLayout>
  )
}
