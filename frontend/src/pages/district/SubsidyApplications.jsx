import { useState } from 'react'
import { Check, Wallet, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { dateTime } from '../../format'
import SubsidyStatus from '../../components/SubsidyStatus'
import { DemoNote, Empty, ErrorNote, Skeleton } from '../../components/ui'

/** Tuman: subsidiya arizalari ro'yxati, Tasdiqlash / Rad etish. */
export default function SubsidyApplications() {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/district/subsidies')
  const [busy, setBusy] = useState(null)

  async function decide(a, decision) {
    setBusy(a.id)
    try { await api.patch(`/api/district/subsidies/${a.id}`, { decision }) ; reload() } catch { /* toast ko'rsatildi */ } finally { setBusy(null) }
  }
  return (
    <div className="space-y-6">
      <h2 className="text-lg font-bold">{t('subsidy.districtTitle')}</h2>
      <DemoNote />
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? <div className="card"><Empty icon={Wallet} text={t('subsidy.emptyDistrict')} /></div> : (
        <div className="card !p-2">
          <ul className="divide-y divide-ink/5">
            {data.map((a) => {
              const open = a.status === 'submitted' || a.status === 'review'
              return (
                <li key={a.id} className="flex flex-wrap items-center justify-between gap-4 p-4 text-sm">
                  <div className="min-w-0 space-y-1">
                    <p className="font-semibold">{a.farmer_name} <span className="font-normal text-muted">· {a.farm_name}</span></p>
                    <p>{t(`subsidy.p_${a.program_code}`, { defaultValue: a.program_name })} · {a.area_ha} {t('common.ga')}</p>
                    {a.note && <p className="text-muted">{a.note}</p>}
                    <p className="text-xs text-muted">{dateTime(a.created_at)}</p>
                    <SubsidyStatus status={a.status} />
                  </div>
                  {open && (
                    <div className="flex gap-2">
                      <button className="btn-primary !px-4" disabled={busy === a.id} onClick={() => decide(a, 'approved')}><Check size={16} />{t('subsidy.approve')}</button>
                      <button className="btn-ghost !px-4" disabled={busy === a.id} onClick={() => decide(a, 'rejected')}><X size={16} />{t('subsidy.reject')}</button>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        </div>
      )}
    </div>
  )
}
