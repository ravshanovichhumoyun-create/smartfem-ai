import { useEffect } from 'react'
import { motion } from 'framer-motion'
import { X } from 'lucide-react'
import { useTranslation } from 'react-i18next'

/** Forma oynasi: mobilda pastdan chiqadi, Esc yoki fon bosilsa yopiladi. Ichi o'ziga siljiydi. */
export default function FormModal({ title, onClose, children, wide = false }) {
  const { t } = useTranslation()
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <motion.div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 sm:items-center sm:p-4" onClick={onClose}
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.2 }}>
      <motion.div role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}
        className={`relative max-h-[92vh] w-full overflow-y-auto rounded-t-2xl bg-surface p-6 shadow-lg ${wide ? 'sm:max-w-2xl' : 'sm:max-w-lg'} sm:rounded-2xl`}
        initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25, ease: 'easeOut' }}>
        <button onClick={onClose} aria-label={t('common.close')} className="absolute right-4 top-4 rounded-lg p-1 text-muted hover:bg-ink/5"><X size={18} /></button>
        <h3 className="pr-8 text-lg">{title}</h3>
        <div className="mt-4">{children}</div>
      </motion.div>
    </motion.div>
  )
}

/** Forma maydoni: yorliq + kiritish. */
export function Row({ label, children }) {
  return <label className="block"><span className="label">{label}</span>{children}</label>
}

/** Bugungi sana "2026-12-17" (kompyuter vaqti bo'yicha). */
export const todayStr = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
