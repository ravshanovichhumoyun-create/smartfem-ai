// Til sozlamasi: o'zbekcha (asosiy), ruscha, inglizcha. Tanlov localStorage'da saqlanadi.
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import uz from './locales/uz.json'
import ru from './locales/ru.json'
import en from './locales/en.json'

export const LANGS = [
  { code: 'uz', label: "O'zbekcha" },
  { code: 'ru', label: 'Русский' },
  { code: 'en', label: 'English' },
]
const KEY = 'agro_lang'

const saved = (() => { try { return localStorage.getItem(KEY) } catch { return null } })()

i18n.use(initReactI18next).init({
  resources: { uz: { translation: uz }, ru: { translation: ru }, en: { translation: en } },
  lng: LANGS.some((l) => l.code === saved) ? saved : 'uz',
  fallbackLng: 'uz',
  nsSeparator: false, // kalitlarda ":" yo'q, qiymatlarda bo'lishi mumkin
  interpolation: { escapeValue: false },
})
document.documentElement.lang = i18n.language

/** Tilni almashtiradi va eslab qoladi. */
export function setLanguage(code) {
  try { localStorage.setItem(KEY, code) } catch { /* saqlab bo'lmadi */ }
  document.documentElement.lang = code
  return i18n.changeLanguage(code)
}

/** Serverdan kelgan qiymatni (ish turi, ekin, bosqich...) tarjima qiladi; tarjimasi yo'q bo'lsa o'zini qaytaradi. */
export const tr = (group, value) => (value == null ? value : i18n.t(`${group}.${value}`, { defaultValue: value }))

export default i18n
