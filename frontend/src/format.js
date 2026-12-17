// Sana, pul va raqam formatlari (o'zbekcha)
const MONTHS = ['Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyn', 'Iyl', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek']

export const money = (n) => `${Math.round(n || 0).toLocaleString('ru-RU')} so'm`
export const monthLabel = (ym) => MONTHS[Number(ym.slice(5, 7)) - 1]
export const monthLong = (ym) => `${ym.slice(0, 4)}-yil, ${monthLabel(ym)}`

/** "2026-12-17T09:30:00" -> "17 Dek, 09:30" */
export function dateTime(iso) {
  const d = new Date(iso)
  return `${d.getDate()} ${MONTHS[d.getMonth()]}, ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

export const pct = (x) => `${Math.round(x * 100)}%`
