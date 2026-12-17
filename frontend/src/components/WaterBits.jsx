import { useState } from 'react'
import { Archive, Info, WifiOff } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { dateTime } from '../format'

export const WATER_COLORS = { red: '#D64545', yellow: '#E8A317', green: '#22A06B', none: '#9AA5A0' }
export const m3 = (n) => Math.round(n || 0).toLocaleString('ru-RU')

/** Holat belgisi: rangli nuqta + matn (qizil/sariq/yashil). */
export function StatusPill({ status }) {
  const { t } = useTranslation()
  const tone = { red: 'bg-bad/10 text-bad', yellow: 'bg-warn/15 text-warn', green: 'bg-ok/15 text-ok', none: 'bg-ink/5 text-muted' }[status] || 'bg-ink/5 text-muted'
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${tone}`}><i className="h-2 w-2 rounded-full" style={{ background: WATER_COLORS[status] }} />{t(`water.${status}`)}</span>
}

/** Pastki izoh: ma'lumot manbai, yangilangan vaqt va internet yo'qligi haqida ogohlantirish. */
export function WaterFoot({ data }) {
  const { t } = useTranslation()
  return (
    <div className="space-y-1 text-xs text-muted">
      {data?.stale && <p className="flex items-center gap-1.5 text-warn"><WifiOff size={13} />{t('water.stale')}</p>}
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="flex items-center gap-1.5"><Info size={13} />{t('water.source')}</span>
        {data?.updated_at && <span>{t(data.period === 'july' ? 'water.fetched' : 'water.updated', { time: dateTime(data.updated_at) })}</span>}
      </p>
    </div>
  )
}

/** Tavsiya holati belgisi: yangi / yuborildi / bajarildi. */
export function RecStatus({ status }) {
  const { t } = useTranslation()
  const tone = { new: 'bg-primary-light text-brand', sent: 'bg-warn/15 text-warn', done: 'bg-ok/15 text-ok' }[status]
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${tone}`}>{t(`water.${status}`)}</span>
}

/** Tanlangan davr (jonli / iyul 2026) brauzerda eslab qolinadi; tuman va respublika sahifalari bir xil davrni ko'radi. */
export function usePeriod() {
  const [period, set] = useState(() => localStorage.getItem('water_period') || 'live')
  return [period, (p) => { localStorage.setItem('water_period', p); set(p) }]
}

/** "Davr" tanlovi: Bugun (jonli) | Iyul 2026 (tarixiy). */
export function PeriodSwitch({ value, onChange }) {
  const { t } = useTranslation()
  return (
    <div role="radiogroup" aria-label={t('water.period')} className="inline-grid grid-cols-2 gap-1 rounded-xl bg-ink/5 p-1 text-sm font-semibold">
      {[['live', 'periodLive'], ['july', 'periodJuly']].map(([v, k]) => (
        <button key={v} role="radio" aria-checked={value === v} onClick={() => onChange(v)}
          className={`rounded-lg px-3 py-2 transition ${value === v ? 'bg-surface text-text shadow-sm' : 'text-muted hover:text-text'}`}>{t(`water.${k}`)}</button>
      ))}
    </div>
  )
}

/** Ta'minot rejimi (tabiiy / kanal bilan) ham eslab qolinadi. */
export function useMode() {
  const [mode, set] = useState(() => localStorage.getItem('water_mode') || 'canal')
  return [mode, (m) => { localStorage.setItem('water_mode', m); set(m) }]
}

/** "Tabiiy ta'minot" | "Kanal bilan" tanlovi. */
export function ModeSwitch({ value, onChange }) {
  const { t } = useTranslation()
  return (
    <div role="radiogroup" aria-label={t('water.mode')} className="inline-grid grid-cols-2 gap-1 rounded-xl bg-ink/5 p-1 text-sm font-semibold">
      {[['natural', 'modeNatural'], ['canal', 'modeCanal']].map(([v, k]) => (
        <button key={v} role="radio" aria-checked={value === v} onClick={() => onChange(v)}
          className={`rounded-lg px-3 py-2 transition ${value === v ? 'bg-surface text-text shadow-sm' : 'text-muted hover:text-text'}`}>{t(`water.${k}`)}</button>
      ))}
    </div>
  )
}

/** Kanal limiti yonidagi belgi: bu limitlar demo. */
export function DemoLimit() {
  const { t } = useTranslation()
  return <span className="rounded-full bg-warn/15 px-2 py-0.5 text-[11px] font-semibold text-warn">{t('water.demoLimit')}</span>
}

/** Tarixiy rejimda aniq yozuv (ekranning yuqorisida). */
export function HistoryBanner({ period }) {
  const { t } = useTranslation()
  if (period !== 'july') return null
  return (
    <div className="flex items-start gap-3 rounded-2xl bg-warn/15 p-4 text-sm">
      <Archive size={18} className="mt-0.5 shrink-0 text-warn" />
      <div><p className="font-bold">{t('water.historyNote')}</p><p className="mt-0.5 text-xs text-muted">{t('water.historyNoSend')}</p></div>
    </div>
  )
}
