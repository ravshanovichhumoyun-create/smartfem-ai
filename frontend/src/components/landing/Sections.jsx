import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useTranslation } from 'react-i18next'
import { Sprout, Landmark, Store, Check, Send, Cpu, Eye, Stethoscope, Droplets, Mic, ClipboardList, Banknote, ShoppingCart,
  Link2, ShieldCheck, Smartphone, Languages, ChevronDown } from 'lucide-react'
import Reveal from '../Reveal'
import { prefersReducedMotion } from '../../hooks'

/** "Kimga foydali": Fermer, Davlat, Do'kon. */
export function WhoFor() {
  const { t } = useTranslation()
  const ROLES = [
    { icon: Sprout, k: 'farmer', n: 5 },
    { icon: Landmark, k: 'gov', n: 4 },
    { icon: Store, k: 'shop', n: 2 },
  ]
  return (
    <section className="mx-auto max-w-6xl px-6 py-20">
      <Reveal><h2 className="text-3xl md:text-4xl">{t('landing.whoTitle')}</h2></Reveal>
      <div className="mt-8 grid gap-6 md:grid-cols-3">
        {ROLES.map(({ icon: Icon, k, n }, i) => (
          <Reveal key={k} delay={i * 0.08} className="card">
            <span className="icon-chip h-12 w-12"><Icon size={24} /></span>
            <h3 className="mt-4 text-xl">{t(`landing.who_${k}`)}</h3>
            <ul className="mt-4 space-y-2">
              {Array.from({ length: n }, (_, j) => (
                <li key={j} className="flex items-center gap-2 text-sm"><Check size={16} className="shrink-0 text-ok" />{t(`landing.who_${k}${j + 1}`)}</li>
              ))}
            </ul>
          </Reveal>
        ))}
      </div>
    </section>
  )
}

/** "Qanday ishlaydi": 3 qadam, orasida chiziladigan chiziq. */
export function How() {
  const { t } = useTranslation()
  const STEPS = [{ icon: Send, k: 'h1' }, { icon: Cpu, k: 'h2' }, { icon: Eye, k: 'h3' }]
  const reduced = prefersReducedMotion()
  return (
    <section className="bg-gradient-to-b from-primary-light via-primary-light to-bg py-20">
      <div className="mx-auto max-w-6xl px-6">
        <Reveal><h2 className="text-3xl md:text-4xl">{t('landing.how')}</h2></Reveal>
        <div className="relative mt-10 grid gap-10 md:grid-cols-3 md:gap-6">
          {/* Chiziq: kompyuterda gorizontal, telefonda vertikal */}
          <motion.span className="absolute left-[calc(16.7%+28px)] right-[calc(16.7%+28px)] top-7 hidden h-0.5 origin-left rounded bg-primary/40 md:block"
            initial={{ scaleX: reduced ? 1 : 0 }} whileInView={{ scaleX: 1 }} viewport={{ once: true }} transition={{ duration: 1.2, ease: 'easeOut', delay: 0.2 }} />
          <motion.span className="absolute bottom-10 left-7 top-7 w-0.5 origin-top rounded bg-primary/40 md:hidden"
            initial={{ scaleY: reduced ? 1 : 0 }} whileInView={{ scaleY: 1 }} viewport={{ once: true }} transition={{ duration: 1.2, ease: 'easeOut', delay: 0.2 }} />
          {STEPS.map(({ icon: Icon, k }, i) => (
            <Reveal key={k} delay={i * 0.25} className="relative flex items-center gap-4 md:flex-col md:text-center">
              <span className="relative z-10 grid h-14 w-14 shrink-0 place-items-center rounded-full bg-gradient-to-br from-primary to-forest text-white shadow-md"><Icon size={24} /></span>
              <div><p className="text-xs font-semibold text-muted">{t('landing.step', { n: i + 1 })}</p><p className="font-bold">{t(`landing.${k}`)}</p></div>
            </Reveal>
          ))}
        </div>
        <Reveal><p className="mt-10 text-sm text-muted">{t('landing.agro')}</p></Reveal>
      </div>
    </section>
  )
}

/** Imkoniyatlar: 6 ta kichik karta. */
export function Features() {
  const { t } = useTranslation()
  const ITEMS = [Stethoscope, Droplets, Mic, ClipboardList, Banknote, ShoppingCart]
  return (
    <section className="mx-auto max-w-6xl px-6 py-20">
      <Reveal><h2 className="text-3xl md:text-4xl">{t('landing.featTitle')}</h2></Reveal>
      <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-3 md:gap-6">
        {ITEMS.map((Icon, i) => (
          <Reveal key={i} delay={(i % 3) * 0.06} className="card group !p-5">
            <span className="icon-chip h-11 w-11 transition-transform duration-200 group-hover:scale-105"><Icon size={22} /></span>
            <h3 className="mt-3 text-base md:text-lg">{t(`landing.feat${i + 1}`)}</h3>
          </Reveal>
        ))}
      </div>
    </section>
  )
}

/** "Nega biz": 4 punkt. */
export function Why() {
  const { t } = useTranslation()
  const ITEMS = [Link2, ShieldCheck, Smartphone, Languages]
  return (
    <section className="bg-forest py-20 text-white">
      <div className="mx-auto max-w-6xl px-6">
        <Reveal><h2 className="text-3xl md:text-4xl">{t('landing.whyTitle')}</h2></Reveal>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 md:gap-6">
          {ITEMS.map((Icon, i) => (
            <Reveal key={i} delay={(i % 2) * 0.08} className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.06] p-5">
              <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-accent/20 text-accent"><Icon size={24} /></span>
              <p className="font-semibold">{t(`landing.why${i + 1}`)}</p>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}

/** Ko'p so'raladigan savollar: ochiluvchi. */
export function Faq() {
  const { t } = useTranslation()
  const [open, setOpen] = useState(0)
  return (
    <section className="mx-auto max-w-3xl px-6 py-20">
      <Reveal><h2 className="text-3xl md:text-4xl">{t('landing.faqTitle')}</h2></Reveal>
      <div className="mt-8 space-y-3">
        {[1, 2, 3, 4, 5].map((n, i) => (
          <Reveal key={n} delay={i * 0.05} className="card !border-l !p-0">
            <button type="button" aria-expanded={open === i} onClick={() => setOpen(open === i ? -1 : i)}
              className="flex w-full items-center justify-between gap-4 p-5 text-left font-semibold">
              {t(`landing.q${n}`)}
              <ChevronDown size={18} className={`shrink-0 transition-transform duration-200 ${open === i ? 'rotate-180' : ''}`} />
            </button>
            <AnimatePresence initial={false}>
              {open === i && (
                <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: prefersReducedMotion() ? 0 : 0.25, ease: 'easeOut' }} className="overflow-hidden">
                  <p className="px-5 pb-5 text-sm text-muted">{t(`landing.a${n}`)}</p>
                </motion.div>
              )}
            </AnimatePresence>
          </Reveal>
        ))}
      </div>
    </section>
  )
}
