// Sana, pul va raqam formatlari (tanlangan tilda)
import i18n from './i18n'

const months = () => i18n.t('months', { returnObjects: true })

export const money = (n) => `${Math.round(n || 0).toLocaleString('ru-RU')} ${i18n.t('common.som')}`
export const monthLabel = (ym) => months()[Number(ym.slice(5, 7)) - 1]
export const monthLong = (ym) => i18n.t('monthLong', { year: ym.slice(0, 4), month: monthLabel(ym) })

/** "2026-12-17T09:30:00" -> "17 Dek, 09:30" */
export function dateTime(iso) {
  const d = new Date(iso)
  return `${d.getDate()} ${months()[d.getMonth()]}, ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

export const pct = (x) => `${Math.round(x * 100)}%`
