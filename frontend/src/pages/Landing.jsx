import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { QRCodeSVG } from 'qrcode.react'
import { Mic, Camera, BarChart3, Send, Sprout, Landmark, CloudSun, Gift, Bell } from 'lucide-react'
import Reveal from '../components/Reveal'
import CountUp from '../components/CountUp'
import Footer from '../components/Footer'
import Logo from '../components/Logo'
import { BOT_URL } from '../api'
import { prefersReducedMotion } from '../hooks'

const VIDEOS = [1, 2, 3, 4].map((n) => `/videos/video${n}.mp4`)

/** Orqa fon: 4 video har 8 soniyada 1s crossfade bilan almashadi. Yuklanmasa yashil fon qoladi. */
function HeroVideos() {
  const [index, setIndex] = useState(0)
  const refs = useRef([])
  const reduced = prefersReducedMotion()

  useEffect(() => {
    if (reduced) return undefined
    const timer = setInterval(() => setIndex((i) => (i + 1) % VIDEOS.length), 8000)
    return () => clearInterval(timer)
  }, [reduced])

  useEffect(() => {
    if (reduced) return undefined
    const next = refs.current[index]
    if (next) { next.currentTime = 0; next.play().catch(() => {}) }
    // Oldingisi crossfade tugagach to'xtatiladi (resurs tejash)
    const t = setTimeout(() => refs.current.forEach((v, i) => v && i !== index && v.pause()), 1100)
    return () => clearTimeout(t)
  }, [index, reduced])

  return (
    <div className="absolute inset-0 bg-gradient-to-br from-primary to-[#12452c]">
      {VIDEOS.map((src, i) => (
        <video key={src} ref={(el) => (refs.current[i] = el)} src={src} muted loop playsInline preload={i === 0 ? 'auto' : 'metadata'}
          autoPlay={i === 0 && !reduced} onError={(e) => (e.currentTarget.style.display = 'none')}
          className="absolute inset-0 h-full w-full object-cover transition-opacity duration-1000 motion-reduce:transition-none"
          style={{ opacity: i === index ? 1 : 0 }} />
      ))}
      <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/40 to-black/70" />
    </div>
  )
}

const PROBLEMS = [
  { value: <CountUp to={40} prefix="~" suffix="%" />, text: "Hosil zararkunanda va kasallik tufayli yo'qoladi (FAO)" },
  { value: <><CountUp to={9} suffix="%" /> → <CountUp to={14} suffix="%" /></>, text: "Suv taqchilligi o'sishi kutilmoqda (Qishloq xo'jaligi vaziri, 2025)" },
  { value: <><CountUp to={3.5} decimals={1} /> mln</>, text: "Qishloq xo'jaligida band odamlar" },
]
const SOLUTIONS = [
  { icon: Mic, title: 'Ovoz bilan qayd', text: 'Ishni aytasiz, tizim yozadi.' },
  { icon: Camera, title: "AI o'simlik doktori", text: 'Rasm yuboring, diagnoz oling.' },
  { icon: BarChart3, title: 'Davlat uchun monitoring', text: "Real vaqtda, moliyasiz." },
]
const STEPS = [
  { icon: Send, title: "Botga yuboring" },
  { icon: Sprout, title: 'AI tushunadi' },
  { icon: Landmark, title: 'Hisobot tayyor' },
]
const BOT_FEATURES = [
  { icon: Mic, text: 'Ovozli ish qaydi' },
  { icon: Camera, text: "Rasm bo'yicha diagnoz" },
  { icon: CloudSun, text: "Ertalabki ob-havo va sug'orish" },
  { icon: Gift, text: "Do'konlardan chegirma" },
]

export default function Landing() {
  return (
    <div>
      <section className="relative flex min-h-screen flex-col text-white">
        <HeroVideos />
        <div className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-5">
          <Logo light />
        </div>
        <div className="relative z-10 mx-auto flex w-full max-w-6xl flex-1 flex-col justify-center px-6 pb-24">
          <Reveal inView={false}>
            <h1 className="max-w-2xl text-4xl leading-tight md:text-6xl">Fermer gapiradi, dala yoziladi</h1>
            <p className="mt-4 max-w-xl text-lg text-white/85">Ovoz va rasm — Telegramda. Natija — panelda.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/login" className="btn-accent">Kirish</Link>
              <a href={BOT_URL} target="_blank" rel="noreferrer" className="btn border border-white/50 text-white">
                <Send size={16} /> Telegram bot
              </a>
            </div>
          </Reveal>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-20">
        <Reveal><h2 className="text-3xl md:text-4xl">Muammo</h2></Reveal>
        <div className="mt-8 grid gap-6 md:grid-cols-3">
          {PROBLEMS.map((p, i) => (
            <Reveal key={i} delay={i * 0.08} className="card">
              <p className="text-4xl font-bold text-primary md:text-5xl">{p.value}</p>
              <p className="mt-3 text-sm text-muted">{p.text}</p>
            </Reveal>
          ))}
        </div>
        <Reveal><h2 className="mt-16 text-3xl md:text-4xl">Yechim</h2></Reveal>
        <div className="mt-8 grid gap-6 md:grid-cols-3">
          {SOLUTIONS.map(({ icon: Icon, title, text }, i) => (
            <Reveal key={title} delay={i * 0.08} className="card">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-primary-light text-primary"><Icon size={22} /></span>
              <h3 className="mt-4 text-lg">{title}</h3>
              <p className="mt-1 text-sm text-muted">{text}</p>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="bg-primary-light py-20">
        <div className="mx-auto max-w-6xl px-6">
          <Reveal><h2 className="text-3xl md:text-4xl">Qanday ishlaydi</h2></Reveal>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {STEPS.map(({ icon: Icon, title }, i) => (
              <Reveal key={title} delay={i * 0.08} className="card flex items-center gap-4">
                <span className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-primary text-white"><Icon size={22} /></span>
                <div><p className="text-xs font-semibold text-muted">{i + 1}-qadam</p><p className="font-bold">{title}</p></div>
              </Reveal>
            ))}
          </div>
          <Reveal><p className="mt-8 text-sm text-muted">Hisobotni Agroportalga tayyor holda beradi — fermer ikki marta yozmaydi.</p></Reveal>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-20">
        <Reveal className="card grid items-center gap-10 md:grid-cols-[1fr_auto] md:p-10">
          <div>
            <h2 className="text-3xl">@agro_platforma_uz_bot</h2>
            <ul className="mt-6 grid gap-3 sm:grid-cols-2">
              {BOT_FEATURES.map(({ icon: Icon, text }) => (
                <li key={text} className="flex items-center gap-3 text-sm">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-primary-light text-primary"><Icon size={18} /></span>{text}
                </li>
              ))}
            </ul>
            <a href={BOT_URL} target="_blank" rel="noreferrer" className="btn-primary mt-8"><Send size={16} /> Botni ochish</a>
          </div>
          <div className="mx-auto rounded-2xl border border-black/5 p-4">
            <QRCodeSVG value={BOT_URL} size={148} fgColor="#1C2421" />
            <p className="mt-2 flex items-center justify-center gap-1 text-xs text-muted"><Bell size={12} /> Skanerlang</p>
          </div>
        </Reveal>
      </section>
      <Footer />
    </div>
  )
}
