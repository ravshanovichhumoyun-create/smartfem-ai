import { AlertCircle } from 'lucide-react'

/** Yuklanish skeleti. */
export function Skeleton({ className = 'h-24' }) {
  return <div className={`animate-pulse rounded-2xl bg-black/5 motion-reduce:animate-none ${className}`} />
}

/** Bo'sh holat: ikonka + 1 jumla. */
export function Empty({ icon: Icon, text }) {
  return (
    <div className="flex flex-col items-center gap-3 py-10 text-center text-muted">
      <span className="grid h-12 w-12 place-items-center rounded-full bg-primary-light text-primary"><Icon size={22} /></span>
      <p className="text-sm">{text}</p>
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
    muted: 'bg-black/5 text-muted', primary: 'bg-primary-light text-primary' }
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${tones[tone]}`}>{children}</span>
}
