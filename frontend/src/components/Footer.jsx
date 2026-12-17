import { Link } from 'react-router-dom'
import Logo from './Logo'
import { BOT_URL } from '../api'

/** Landing pastki qismi: logo, havolalar, yordam xizmati (demo ma'lumotlar). */
export default function Footer() {
  return (
    <footer className="bg-text text-white/80">
      <div className="mx-auto grid max-w-6xl gap-8 px-6 py-12 md:grid-cols-3">
        <div className="space-y-3">
          <Logo light />
          <p className="text-sm">Fermer ovoz yuboradi, davlat real vaqtda ko'radi.</p>
        </div>
        <div className="space-y-2 text-sm">
          <p className="font-semibold text-white">Havolalar</p>
          <Link to="/" className="block hover:text-white">Bosh sahifa</Link>
          <Link to="/login" className="block hover:text-white">Kirish</Link>
          <a href={BOT_URL} target="_blank" rel="noreferrer" className="block hover:text-white">Telegram bot</a>
        </div>
        <div className="space-y-2 text-sm">
          <p className="font-semibold text-white">Yordam xizmati</p>
          <p>Call-markaz: +998 (00) 000-00-00 (demo)</p>
          <p>Telegram: @agro_platforma_uz_bot</p>
          <p>Email: support@agro.demo</p>
        </div>
      </div>
      <p className="border-t border-white/10 py-4 text-center text-xs">© 2026 Agro Platforma — startap prototipi</p>
    </footer>
  )
}
