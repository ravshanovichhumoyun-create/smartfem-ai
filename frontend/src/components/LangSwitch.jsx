import { Globe } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { LANGS, setLanguage } from '../i18n'

/** Til tanlash (UZ / RU / EN). light=true bo'lsa qorong'i fon ustida (landing hero). */
export default function LangSwitch({ light = false }) {
  const { i18n, t } = useTranslation()
  return (
    <div role="group" aria-label={t('settings.language')}
      className={`inline-flex items-center gap-1 rounded-xl p-1 text-xs font-semibold ${light ? 'bg-white/15 text-white backdrop-blur' : 'bg-ink/5 text-muted'}`}>
      <Globe size={14} className="ml-1.5 shrink-0" aria-hidden="true" />
      {LANGS.map(({ code }) => (
        <button key={code} onClick={() => setLanguage(code)} aria-pressed={i18n.language === code}
          className={`rounded-lg px-2 py-1 uppercase transition ${i18n.language === code ? (light ? 'bg-white text-[#1C2421]' : 'bg-surface text-text shadow-sm') : 'hover:opacity-80'}`}>
          {code}
        </button>
      ))}
    </div>
  )
}
