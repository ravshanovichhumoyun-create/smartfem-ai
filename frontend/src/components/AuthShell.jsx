import { motion } from 'framer-motion'
import { useTranslation } from 'react-i18next'
import Logo from './Logo'
import LangSwitch from './LangSwitch'

/** Kirish/ro'yxatdan o'tish qobig'i: to'q yashil fon, chapda katta logo (faqat keng ekranda), o'ngda forma. */
export default function AuthShell({ children, footer }) {
  const { t } = useTranslation()
  return (
    <div className="relative min-h-screen overflow-hidden bg-gradient-to-br from-[#14532D] via-[#1a6a3d] to-[#0B2E18]">
      <div className="pointer-events-none absolute -left-24 -top-24 h-96 w-96 rounded-full bg-accent/15 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 right-0 h-[28rem] w-[28rem] rounded-full bg-[#DCFCE7]/10 blur-3xl" />
      <div className="relative mx-auto grid min-h-screen max-w-6xl items-center gap-10 px-4 py-8 lg:grid-cols-2">
        <motion.div initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} className="hidden text-white lg:block">
          <img src="/logo-round.png" alt="SmartFem AI" className="h-40 w-40 animate-breathe rounded-full shadow-2xl shadow-black/30 ring-4 ring-white/20 motion-reduce:animate-none" />
          <h2 className="mt-8 text-4xl font-bold">SmartFem <span className="text-accent">AI</span></h2>
          <p className="mt-3 max-w-sm text-lg text-white/80">{t('landing.heroText')}</p>
        </motion.div>
        <div className="mx-auto w-full max-w-md space-y-5">
          <div className="flex items-center justify-between gap-3 lg:justify-end">
            <div className="lg:hidden"><Logo light size={34} /></div>
            <LangSwitch light />
          </div>
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-5">{children}</motion.div>
          {footer && <p className="text-center text-sm text-white/80">{footer}</p>}
        </div>
      </div>
    </div>
  )
}
