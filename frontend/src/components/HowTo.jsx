import { useState } from 'react'
import { X } from 'lucide-react'
import { useTranslation } from 'react-i18next'

/** Sahifa tepasidagi yopiladigan "Qanday ishlatish" banneri (logo + 2-3 qadam). Yopilganda eslab qolinadi. */
export default function HowTo({ id }) {
  const { t, i18n } = useTranslation()
  const key = `howto_${id}`
  const [hidden, setHidden] = useState(() => { try { return localStorage.getItem(key) === '1' } catch { return false } })
  const steps = t(`howto.${id}`, { returnObjects: true, defaultValue: null })
  if (hidden || !Array.isArray(steps) || !i18n.exists(`howto.${id}`)) return null
  const close = () => { try { localStorage.setItem(key, '1') } catch { /* saqlab bo'lmadi */ } setHidden(true) }
  return (
    <div className="relative mb-5 flex items-start gap-3 rounded-2xl bg-gradient-to-r from-forest to-primary p-4 pr-10 text-white shadow-md shadow-forest/15">
      <img src="/logo-round.png" alt="" width={36} height={36} className="mt-0.5 h-9 w-9 shrink-0 rounded-full ring-2 ring-white/30" />
      <div className="min-w-0">
        <p className="text-sm font-bold text-accent">{t('howto.title')}</p>
        <ol className="mt-1 flex flex-col gap-x-6 gap-y-0.5 text-sm text-white/95 sm:flex-row sm:flex-wrap">
          {steps.map((s, i) => <li key={s} className="flex gap-2"><b className="text-accent">{i + 1}.</b>{s}</li>)}
        </ol>
      </div>
      <button onClick={close} aria-label={t('common.close')} className="absolute right-2 top-2 rounded-lg p-1.5 text-white/70 hover:bg-white/10 hover:text-white"><X size={16} /></button>
    </div>
  )
}
