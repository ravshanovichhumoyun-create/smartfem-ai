import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import Logo from './Logo'
import { BOT_URL } from '../api'

/** Landing pastki qismi: logo, havolalar, yordam xizmati (demo ma'lumotlar). */
export default function Footer() {
  const { t } = useTranslation()
  return (
    <footer className="bg-gradient-to-b from-[#14532D] to-[#0B2E18] text-white/80">
      <div className="mx-auto grid max-w-6xl gap-8 px-6 py-12 md:grid-cols-3">
        <div className="space-y-3">
          <Logo light />
          <p className="text-sm">{t('footer.tagline')}</p>
        </div>
        <div className="space-y-2 text-sm">
          <p className="font-semibold text-white">{t('footer.links')}</p>
          <Link to="/" className="block hover:text-white">{t('footer.home')}</Link>
          <Link to="/login" className="block hover:text-white">{t('footer.login')}</Link>
          <a href={BOT_URL} target="_blank" rel="noreferrer" className="block hover:text-white">{t('footer.bot')}</a>
        </div>
        <div className="space-y-2 text-sm">
          <p className="font-semibold text-white">{t('footer.help')}</p>
          <p>{t('footer.call')}</p>
          <p>{t('footer.telegram')}</p>
          <p>{t('footer.email')}</p>
        </div>
      </div>
      <p className="border-t border-white/10 py-4 text-center text-xs">{t('footer.copy')}</p>
    </footer>
  )
}
