import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

/** Ma'lumotni har 5 soniyada yangilab turadi (bot'dan kelganlar o'zi paydo bo'ladi). */
export function usePoll(path, ms = 5000) {
  const [state, setState] = useState({ data: null, error: null, loading: true })
  const [tick, setTick] = useState(0)
  const reload = useCallback(() => setTick((n) => n + 1), [])

  useEffect(() => {
    if (!path) return undefined
    let alive = true
    const load = async () => {
      if (document.hidden) return
      try {
        const data = await api.get(path)
        if (alive) setState({ data, error: null, loading: false })
      } catch (e) {
        if (alive) setState((s) => ({ ...s, error: e.message, loading: false }))
      }
    }
    load()
    const timer = setInterval(load, ms)
    return () => { alive = false; clearInterval(timer) }
  }, [path, ms, tick])

  return { ...state, reload }
}

/** Foydalanuvchi "harakatni kamaytirish"ni yoqganmi. */
export const prefersReducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
