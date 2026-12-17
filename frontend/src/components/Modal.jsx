import { useEffect } from 'react'
import { motion } from 'framer-motion'
import { X } from 'lucide-react'

/** Oddiy modal: Esc yoki fon bosilsa yopiladi. */
export default function Modal({ title, children, onClose }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <motion.div className="fixed inset-0 z-50 grid place-items-center bg-black/40 p-4" onClick={onClose}
      initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
      <motion.div role="dialog" aria-modal="true" className="card relative w-full max-w-sm" onClick={(e) => e.stopPropagation()}
        initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
        <button onClick={onClose} aria-label="Yopish" className="absolute right-4 top-4 text-muted"><X size={18} /></button>
        <h3 className="pr-6 text-lg">{title}</h3>
        <div className="mt-3 text-sm text-muted">{children}</div>
        <button onClick={onClose} className="btn-primary mt-5 w-full">Tushunarli</button>
      </motion.div>
    </motion.div>
  )
}
