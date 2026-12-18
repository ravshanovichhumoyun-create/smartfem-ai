import { useEffect, useRef, useState } from 'react'
import { useInView } from 'framer-motion'
import { prefersReducedMotion } from '../hooks'

/** Raqam 0 dan 1 soniyada sanab chiqadi (ko'ringanda). Harakat o'chiq bo'lsa darhol oxirgi qiymat. */
export default function CountUp({ to, decimals = 0, prefix = '', suffix = '', duration = 1000, group = false, sep = '.' }) {
  const ref = useRef(null)
  const seen = useInView(ref, { once: true })
  const [value, setValue] = useState(prefersReducedMotion() ? to : 0)

  useEffect(() => {
    if (!seen || prefersReducedMotion()) return undefined
    let frame
    const start = performance.now()
    const step = (now) => {
      const t = Math.min((now - start) / duration, 1)
      setValue(to * (1 - (1 - t) ** 3))
      if (t < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [seen, to, duration])

  return <span ref={ref}>{prefix}{group ? Math.round(value).toLocaleString('ru-RU') : value.toFixed(decimals).replace('.', sep)}{suffix}</span>
}
