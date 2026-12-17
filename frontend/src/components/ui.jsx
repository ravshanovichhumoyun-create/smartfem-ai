import { AlertCircle } from 'lucide-react'
import { useTranslation } from 'react-i18next'

/** Yuklanish skeleti (yorug' chiziq o'tib turadi). */
export function Skeleton({ className = 'h-24' }) {
  return <div className={`skeleton rounded-2xl bg-primary/10 ${className}`} />
}

/** Bo'sh holat: chiroyli ikonka + 1 jumla (+ ixtiyoriy tugma: action={{ label, onClick }}). */
export function Empty({ icon: Icon, text, action }) {
  return (
    <div className="flex flex-col items-center gap-3 py-10 text-center text-muted">
      <span className="grid h-16 w-16 place-items-center rounded-full bg-gradient-to-br from-primary-light to-accent/25 text-brand ring-8 ring-primary-light/40"><Icon size={28} /></span>
      <p className="max-w-xs text-sm">{text}</p>
      {action && <button type="button" className="btn-primary mt-1" onClick={action.onClick}>{action.icon ? <action.icon size={16} /> : null}{action.label}</button>}
    </div>
  )
}

/** Xato xabari. */
export function ErrorNote({ text }) {
  if (!text) return null
  return (
    <p role="alert" className="flex items-start gap-2 rounded-xl bg-bad/10 px-4 py-3 text-sm text-bad">
      <AlertCircle size={16} className="mt-0.5 shrink-0" />{text}
    </p>
  )
}

/** Kichik rangli belgi. */
export function Badge({ tone = 'muted', children }) {
  const tones = { ok: 'bg-ok/15 text-ok', warn: 'bg-warn/15 text-warn', bad: 'bg-bad/10 text-bad',
    muted: 'bg-ink/5 text-muted', primary: 'bg-primary-light text-brand' }
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${tones[tone]}`}>{children}</span>
}

/** Demo moduli ostidagi yozuv (har sahifada). */
export function DemoNote() {
  const { t } = useTranslation()
  return <p className="rounded-xl bg-warn/10 px-4 py-2 text-xs text-warn">{t('demoNote')}</p>
}
