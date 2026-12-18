import { useTranslation } from 'react-i18next'
import { Users, MapPinned, LandPlot, Stethoscope, Droplets, Store, Target } from 'lucide-react'
import Reveal from '../Reveal'
import CountUp from '../CountUp'
import { usePoll } from '../../hooks'

/** Jonli statistika: ochiq /api/public/stats (faqat umumiy sonlar). Har 15 soniyada yangilanadi. */
export default function Stats() {
  const { t } = useTranslation()
  const { data } = usePoll('/api/public/stats', 15000)
  const d = data || {}
  const ITEMS = [
    { icon: Users, key: 'farmers', to: d.farmers },
    { icon: MapPinned, key: 'districts', to: d.districts },
    { icon: LandPlot, key: 'area', to: d.area_ha },
    { icon: Stethoscope, key: 'diagnoses', to: d.diagnoses },
    { icon: Droplets, key: 'water', to: d.water_saved_m3 },
    { icon: Store, key: 'shops', to: d.shops },
  ]
  return (
    <section className="mx-auto max-w-6xl px-6 py-16">
      <Reveal className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <h2 className="text-3xl md:text-4xl">{t('landing.statsTitle')}</h2>
        <span className="whitespace-nowrap rounded-full bg-ink/10 px-3 py-1 text-xs font-semibold text-muted">{t('landing.demoData')}</span>
      </Reveal>
      <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-3 md:gap-6">
        {ITEMS.filter(({ to }) => to > 0).map(({ icon: Icon, key, to }, i) => (
          <Reveal key={key} delay={i * 0.06} className="card flex flex-col gap-3 !p-5">
            <span className="icon-chip h-10 w-10"><Icon size={20} /></span>
            <p className="text-3xl font-bold text-brand md:text-4xl"><CountUp to={to} group /></p>
            <p className="text-xs text-muted md:text-sm">{t(`landing.stat_${key}`)}</p>
          </Reveal>
        ))}
      </div>
      <Reveal><p className="mt-4 text-xs text-muted">{t('landing.statsNote')}</p></Reveal>
      <Reveal className="card card-gold mt-8 flex items-center gap-4 !p-5">
        <span className="icon-chip h-11 w-11"><Target size={22} /></span>
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wide text-muted">{t('landing.pilotTitle')}</p>
          <p className="mt-1 text-sm font-semibold md:text-base">{t('landing.pilotText')}</p>
        </div>
      </Reveal>
    </section>
  )
}
