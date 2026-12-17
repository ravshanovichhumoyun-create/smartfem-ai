import { createContext, useContext, useEffect, useState } from 'react'

const KEY = 'agro_theme'
const ThemeContext = createContext(null)
export const useTheme = () => useContext(ThemeContext)

const systemDark = () => window.matchMedia('(prefers-color-scheme: dark)').matches

/** Rejim: 'light' | 'dark' | 'system'. <html> ga "dark" klassini qo'yadi, tanlov saqlanadi. */
export function ThemeProvider({ children }) {
  const [mode, setModeState] = useState(() => {
    try { return localStorage.getItem(KEY) || 'system' } catch { return 'system' }
  })
  const [prefersDark, setPrefersDark] = useState(systemDark)
  const dark = mode === 'dark' || (mode === 'system' && prefersDark)

  useEffect(() => {
    const query = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = () => setPrefersDark(query.matches)
    query.addEventListener('change', onChange)
    return () => query.removeEventListener('change', onChange)
  }, [])

  useEffect(() => { document.documentElement.classList.toggle('dark', dark) }, [dark])

  const setMode = (m) => {
    try { localStorage.setItem(KEY, m) } catch { /* saqlab bo'lmadi */ }
    setModeState(m)
  }
  return <ThemeContext.Provider value={{ mode, setMode, dark }}>{children}</ThemeContext.Provider>
}
