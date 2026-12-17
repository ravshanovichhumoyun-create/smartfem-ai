import { AnimatePresence, motion } from 'framer-motion'

/** Panel bo'limlari orasida silliq o'tish (fade + slide). Ichidagi kartalar ketma-ket paydo bo'ladi. */
export default function TabView({ id, children }) {
  return (
    <AnimatePresence mode="wait" initial={false}>
      <motion.div key={id} initial={{ opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -16 }}
        transition={{ duration: 0.22, ease: 'easeOut' }} className="stagger">
        {children}
      </motion.div>
    </AnimatePresence>
  )
}
