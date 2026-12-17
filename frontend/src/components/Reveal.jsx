import { motion } from 'framer-motion'

/** Paydo bo'lganda: fade + 8px yuqoriga siljish (yumshoq, qisqa). */
export default function Reveal({ children, delay = 0, className = '', as = 'div', inView = true }) {
  const Tag = motion[as]
  const props = inView
    ? { whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: '-40px' } }
    : { animate: { opacity: 1, y: 0 } }
  return (
    <Tag className={className} initial={{ opacity: 0, y: 8 }} {...props} transition={{ duration: 0.28, ease: 'easeOut', delay }}>
      {children}
    </Tag>
  )
}
