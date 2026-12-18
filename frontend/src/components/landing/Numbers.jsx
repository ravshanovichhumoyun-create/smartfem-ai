import { useRef } from 'react'
import { motion, useInView } from 'framer-motion'
import { useTranslation } from 'react-i18next'
import { Wheat, User, Sparkles } from 'lucide-react'
import Reveal from '../Reveal'
import CountUp from '../CountUp'
import { prefersReducedMotion } from '../../hooks'

const WATER = '#38BDF8'
const GOLD = '#E8A93B'
const GREEN = '#4ADE80'
const MUTE = 'rgba(255,255,255,0.18)'

/** Animatsiya vaqtlari: harakat o'chiq bo'lsa darhol tugallangan holat. */
const tr = (duration, delay = 0) => (prefersReducedMotion() ? { duration: 0 } : { duration, delay, ease: 'easeOut' })

/** 1) Suv rangida to'lib boradigan donut (90%). */
function Donut({ seen }) {
  const r = 52
  const c = 2 * Math.PI * r
  return (
    <svg viewBox="0 0 140 140" className="h-36 w-36" aria-hidden="true">
      <circle cx="70" cy="70" r={r} fill="none" stroke={MUTE} strokeWidth="14" />
      <motion.circle cx="70" cy="70" r={r} fill="none" stroke={WATER} strokeWidth="14" strokeLinecap="round"
        strokeDasharray={c} transform="rotate(-90 70 70)" initial={{ strokeDashoffset: c }}
        animate={{ strokeDashoffset: seen ? c * 0.1 : c }} transition={tr(1.4)} />
      <Droplet x={70} y={70} />
    </svg>
  )
}
const Droplet = ({ x, y }) => <path d={`M${x} ${y - 16} C${x + 14} ${y} ${x + 14} ${y + 14} ${x} ${y + 14} C${x - 14} ${y + 14} ${x - 14} ${y} ${x} ${y - 16}Z`} fill={WATER} opacity=".9" />

/** 2) Katta tomchi to'ladi, so'ng 36% qismi oqib ketadi. */
function BigDrop({ seen }) {
  const path = 'M60 8 C60 8 12 62 12 100 C12 128 33 148 60 148 C87 148 108 128 108 100 C108 62 60 8 60 8Z'
  const reduced = prefersReducedMotion()
  return (
    <svg viewBox="0 0 120 190" className="h-44 w-auto" aria-hidden="true">
      <defs><clipPath id="drop-clip"><path d={path} /></clipPath></defs>
      <path d={path} fill="none" stroke={MUTE} strokeWidth="3" />
      <g clipPath="url(#drop-clip)">
        <motion.rect x="0" width="120" height="150" fill={WATER} initial={{ y: 150 }} animate={{ y: seen ? 8 : 150 }} transition={tr(1.2)} />
        {/* pastki 36% — yo'qoladigan qism */}
        <motion.rect x="0" width="120" y={148 - 0.36 * 140} height={0.36 * 140} fill={GOLD} initial={{ opacity: 0 }} animate={{ opacity: seen ? 0.85 : 0 }} transition={tr(0.5, 1.3)} />
      </g>
      {[40, 60, 80].map((x, i) => (
        <motion.circle key={x} cx={x} r="4" fill={GOLD} initial={{ cy: 150, opacity: 0 }}
          animate={seen && !reduced ? { cy: [150, 186], opacity: [0, 1, 0] } : { cy: 170, opacity: seen ? 0.8 : 0 }}
          transition={reduced ? { duration: 0 } : { duration: 1.2, delay: 1.5 + i * 0.3, repeat: Infinity, ease: 'easeIn' }} />
      ))}
    </svg>
  )
}

/** 3) 10 ta dala: 7 tasi kulrang (eskirgan), 3 tasi yashil; ketma-ket yonadi. */
function Fields({ seen }) {
  return (
    <div className="grid grid-cols-5 gap-3" aria-hidden="true">
      {Array.from({ length: 10 }, (_, i) => {
        const green = i >= 7
        return (
          <motion.span key={i} initial={{ opacity: 0.15, scale: 0.8 }} animate={seen ? { opacity: 1, scale: 1 } : {}} transition={tr(0.3, i * 0.12)}
            style={{ color: green ? GREEN : 'rgba(255,255,255,0.45)' }}>
            <Wheat size={30} />
          </motion.span>
        )
      })}
    </div>
  )
}

/** 4) Oqim diagrammasi: Manba → Kanal → Dala; yo'qotishlar ingichkalashadi. */
function Flow({ seen, labels }) {
  const draw = (delay) => ({ initial: { pathLength: 0 }, animate: { pathLength: seen ? 1 : 0 }, transition: tr(0.9, delay) })
  return (
    <svg viewBox="0 0 300 130" className="w-full max-w-xs" aria-hidden="true">
      <motion.path d="M30 50 H130" stroke={WATER} strokeWidth="34" fill="none" {...draw(0)} />
      <motion.path d="M130 50 H260" stroke={WATER} strokeWidth="18" fill="none" {...draw(0.8)} />
      <motion.path d="M100 50 C100 80 110 95 118 115" stroke={GOLD} strokeWidth="9" fill="none" opacity=".8" {...draw(0.9)} />
      <motion.path d="M190 50 C190 80 196 95 202 115" stroke={GOLD} strokeWidth="5" fill="none" opacity=".8" {...draw(1.5)} />
      {[[30, labels[0]], [130, labels[1]], [260, labels[2]]].map(([x, l]) => (
        <text key={l} x={x} y="14" textAnchor="middle" fill="white" fontSize="11" opacity=".75">{l}</text>
      ))}
    </svg>
  )
}

/** 5) 100 ta odam: 27 tasi yashil rangga bo'yaladi. */
function People({ seen }) {
  return (
    <div className="grid grid-cols-10 gap-1" aria-hidden="true">
      {Array.from({ length: 100 }, (_, i) => (
        <motion.span key={i} initial={{ color: 'rgba(255,255,255,0.25)' }} animate={seen && i < 27 ? { color: GREEN } : {}} transition={tr(0.25, i * 0.035)}
          style={{ color: 'rgba(255,255,255,0.25)' }}><User size={16} /></motion.span>
      ))}
    </div>
  )
}

/** 6) Gorizontal progress bar (YaIMning ~24%). */
function Bar({ seen }) {
  return (
    <div className="h-4 w-full max-w-xs overflow-hidden rounded-full bg-white/15" aria-hidden="true">
      <motion.div className="h-full rounded-full" style={{ background: `linear-gradient(90deg, ${GOLD}, #F6D58B)` }} initial={{ width: 0 }} animate={{ width: seen ? '24%' : 0 }} transition={tr(1.2)} />
    </div>
  )
}

function NumCard({ big, label, source, solution, accent, children, index }) {
  const ref = useRef(null)
  const seen = useInView(ref, { once: true, margin: '-60px' })
  return (
    <Reveal delay={(index % 3) * 0.08} className="h-full">
      <div ref={ref} className="flex h-full flex-col rounded-2xl border border-white/10 bg-white/[0.06] p-6 backdrop-blur-sm">
        <p className="text-5xl font-extrabold leading-none md:text-6xl" style={{ color: accent }}>{big}</p>
        <p className="mt-3 text-sm text-white/80">{label}</p>
        <div className="my-6 flex flex-1 items-center justify-center">{children(seen)}</div>
        <p className="text-xs text-white/50">{source}</p>
        <p className="mt-4 flex items-start gap-2 border-t border-white/10 pt-4 text-sm font-medium text-white">
          <Sparkles size={16} className="mt-0.5 shrink-0" style={{ color: GOLD }} />{solution}
        </p>
      </div>
    </Reveal>
  )
}

/** "Muammo raqamlarda": 6 ta raqam, har birining vizuali va bir qatorli yechimi. */
export default function Numbers() {
  const { t } = useTranslation()
  const dec = t('landing.dec')
  const labels = [t('landing.flowSrc'), t('landing.flowCanal'), t('landing.flowField')]
  const CARDS = [
    { big: <CountUp to={90} suffix="%+" />, accent: WATER, k: 'n1', vis: (s) => <Donut seen={s} /> },
    { big: <><CountUp to={36} suffix="%" /></>, accent: GOLD, k: 'n2', vis: (s) => <BigDrop seen={s} />,
      label: <><CountUp to={39} /> {t('landing.bcm')} → <CountUp to={14} /> {t('landing.bcm')}</> },
    { big: <CountUp to={70} prefix="~" suffix="%" />, accent: GREEN, k: 'n3', vis: (s) => <Fields seen={s} /> },
    { big: <CountUp to={50} prefix="~" suffix="%" />, accent: GOLD, k: 'n4', vis: (s) => <Flow seen={s} labels={labels} /> },
    { big: <><CountUp to={3.5} decimals={1} sep={dec} /> {t('landing.mln')}</>, accent: GREEN, k: 'n5', vis: (s) => <People seen={s} /> },
    { big: <CountUp to={24} prefix="~" suffix="%" />, accent: GOLD, k: 'n6', vis: (s) => <Bar seen={s} /> },
  ]
  return (
    <section className="bg-gradient-to-b from-[#0B2E18] to-forest py-20 text-white">
      <div className="mx-auto max-w-6xl px-6">
        <Reveal><h2 className="text-3xl md:text-4xl">{t('landing.numbersTitle')}</h2></Reveal>
        <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {CARDS.map(({ big, accent, k, vis, label }, i) => (
            <NumCard key={k} index={i} big={big} accent={accent} label={label || t(`landing.${k}`)} source={t(`landing.${k}src`)} solution={t(`landing.${k}fix`)}>{vis}</NumCard>
          ))}
        </div>
      </div>
    </section>
  )
}
