import { CloudSun, Megaphone, Snowflake, Sun } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { monthLabel } from '../../format'
import { Skeleton } from '../../components/ui'

/** Tuman ob-havo xavfi: 3 kunlik prognozda sovuq yoki issiq bo'lsa ogohlantirish va "fermerlarga yuborish". */
export default function Weather({ notify }) {
  const { t } = useTranslation()
  const { data } = usePoll('/api/district/weather', 600000)
  const day = (iso) => `${Number(iso.slice(8))} ${monthLabel(iso)}` // "17 Dek" (tanlangan tilda)
  const frost = data?.risks.filter((r) => r.kind === 'frost') || []
  const heat = data?.risks.filter((r) => r.kind === 'heat') || []

  return (
    <div className="card">
      <h2 className="flex items-center gap-2 text-lg"><CloudSun size={20} className="text-brand" />{t('dp.weather')}</h2>
      {!data ? <Skeleton className="mt-4 h-24" /> : !data.available ? <p className="mt-4 text-sm text-muted">{t('dp.weatherNone')}</p> : (
        <>
          <div className="mt-4 grid grid-cols-3 gap-3 text-center text-sm">
            {data.days.map((d) => (
              <div key={d.date} className="rounded-xl bg-primary-light p-3">
                <p className="text-xs text-muted">{day(d.date)}</p>
                <p className="mt-1 font-bold">{Math.round(d.t_min)}° / {Math.round(d.t_max)}°</p>
                <p className="truncate text-xs text-muted">{t(`weather.${d.condition}`, { defaultValue: d.condition })}</p>
              </div>
            ))}
          </div>
          {data.risks.length === 0 ? <p className="mt-4 text-sm text-ok">{t('dp.weatherOk')}</p> : (
            <div className="mt-4 space-y-3">
              {frost.length > 0 && <p className="flex items-start gap-2 rounded-xl bg-bad/10 p-3 text-sm text-bad"><Snowflake size={16} className="mt-0.5 shrink-0" />{t('dp.frostRisk', { t: Math.round(Math.min(...frost.map((r) => r.value))), days: frost.length })}</p>}
              {heat.length > 0 && <p className="flex items-start gap-2 rounded-xl bg-warn/15 p-3 text-sm text-warn"><Sun size={16} className="mt-0.5 shrink-0" />{t('dp.heatRisk', { t: Math.round(Math.max(...heat.map((r) => r.value))), days: heat.length })}</p>}
              <button className="btn-accent" onClick={() => notify({ audience: 'all', message: data.message })}><Megaphone size={16} />{t('dp.sendFarmers')}</button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
