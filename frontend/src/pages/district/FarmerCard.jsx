import { Megaphone, Phone } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import FormModal from '../../components/FormModal'
import { Badge, ErrorNote, Skeleton } from '../../components/ui'
import { dateTime, pct } from '../../format'

const DOT = { green: '🟢', yellow: '🟡', red: '🔴' }
const SEV = { low: 'ok', medium: 'warn', high: 'bad' }

/** Bo'lim sarlavhasi. */
const H = ({ children }) => <h4 className="mb-2 mt-5 text-sm font-bold">{children}</h4>

/** Fermer kartochkasi: dalalar, ekinlar, diagnozlar, oxirgi faollik, Telegram holati. Moliya va xodimlar YO'Q. */
export default function FarmerCard({ id, onClose, notify }) {
  const { t } = useTranslation()
  const { data: f, error } = usePoll(`/api/district/farmers/${id}`)
  return (
    <FormModal title={f ? f.full_name : t('dp.card')} onClose={onClose} wide>
      <ErrorNote text={error} />
      {!f ? <Skeleton className="h-48" /> : (
        <div className="text-sm">
          <p className="text-muted">{f.farm_name} · {tr('producer', f.producer_type)} · {f.total_area_ha} {t('common.ga')}</p>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge tone={f.status === 'green' ? 'ok' : f.status === 'yellow' ? 'warn' : 'bad'}>{DOT[f.status]} {t(`district.${f.status}`)}</Badge>
            <Badge tone={f.telegram_linked ? 'ok' : 'muted'}>Telegram: {f.telegram_linked ? t('profile.linked') : t('profile.notLinked')}</Badge>
            <a href={`tel:${f.phone}`} className="inline-flex items-center gap-1.5 font-semibold text-brand"><Phone size={14} />{f.phone}</a>
          </div>
          <p className="mt-2 text-muted">{t('dp.lastActive')}: {f.last_activity ? dateTime(f.last_activity) : t('district.never')}</p>

          <H>{t('today.fields')}</H>
          {f.fields.length === 0 ? <p className="text-muted">{t('profile.noFields')}</p> : (
            <ul className="divide-y divide-ink/5">
              {f.fields.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span><b>{x.name}</b> · {tr('crop', x.crop)}{x.stage && <span className="text-muted"> · {tr('stage', x.stage)}</span>}</span>
                  <span className="flex items-center gap-2 text-muted">{x.area_ha} {t('common.ga')}{x.disease && <Badge tone="bad">{tr('disease', x.disease)}</Badge>}</span>
                </li>
              ))}
            </ul>
          )}

          <H>{t('dp.diagnoses')}</H>
          {f.diagnoses.length === 0 ? <p className="text-muted">{t('doctor.empty')}</p> : (
            <ul className="divide-y divide-ink/5">
              {f.diagnoses.map((d) => (
                <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span><b>{tr('disease', d.disease)}</b><span className="text-muted"> · {tr('crop', d.crop)}{d.field ? ` · ${d.field}` : ''} · {dateTime(d.created_at)}</span></span>
                  <span className="flex items-center gap-2">
                    {d.confirmed ? <Badge tone="ok">{t('dp.confirmed')}</Badge> : d.escalate && <Badge tone="warn">{t('dp.toAgro')}</Badge>}
                    <Badge tone={SEV[d.severity]}>{pct(d.confidence)}</Badge>
                  </span>
                </li>
              ))}
            </ul>
          )}

          <H>{t('dp.recentWorks')}</H>
          {f.works.length === 0 ? <p className="text-muted">{t('works.empty')}</p> : (
            <ul className="divide-y divide-ink/5">
              {f.works.map((w, i) => (
                <li key={i} className="flex flex-wrap items-center justify-between gap-2 py-2">
                  <span>{tr('workType', w.type)}{w.field && <span className="text-muted"> · {w.field}</span>}{w.quantity != null && <span className="text-muted"> · {w.quantity} {tr('unit', w.unit)}</span>}</span>
                  <span className="text-muted">{tr('source', w.source)} · {dateTime(w.created_at)}</span>
                </li>
              ))}
            </ul>
          )}

          {f.telegram_linked && (
            <button className="btn-primary mt-6 w-full" onClick={() => { onClose(); notify({ audience: 'manual', farmer_ids: [f.id] }) }}><Megaphone size={16} />{t('dp.msgOne')}</button>
          )}
        </div>
      )}
    </FormModal>
  )
}
