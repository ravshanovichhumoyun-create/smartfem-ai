import { Gift, Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { tr } from '../i18n'
import { pct } from '../format'
import { Badge } from './ui'
import ProductOffers from './ProductOffers'

const SEV = { low: 'ok', medium: 'warn', high: 'bad' }
const BAR = { low: 'bg-ok', medium: 'bg-warn', high: 'bg-bad' }

/** Diagnoz kartasi (saytda ham, yordamchida ham bir xil): ekin, kasallik, ishonch (progress), daraja, nima qilish, chegirma. */
export default function DiagnosisCard({ d }) {
  const { t } = useTranslation()
  const text = d.local || { crop: tr('crop', d.crop), disease: d.disease, actions: d.actions || [], explanation: d.explanation }
  const noPlant = d.disease === "o'simlik topilmadi"
  return (
    <div className="space-y-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="text-base font-bold capitalize">{text.disease}</h3>
        {!noPlant && <Badge tone={SEV[d.severity] || 'muted'}>{tr('severity', d.severity)}</Badge>}
      </div>
      {!noPlant && <p className="text-muted">{text.crop}{d.field_name ? ` · ${d.field_name}` : ''}</p>}
      <div>
        <div className="mb-1 flex justify-between text-xs font-semibold text-muted"><span>{t('doctor.confidenceLabel')}</span><span>{pct(d.confidence)}</span></div>
        <div className="h-2 overflow-hidden rounded-full bg-ink/10" role="progressbar" aria-valuenow={Math.round(d.confidence * 100)} aria-valuemin={0} aria-valuemax={100}>
          <div className={`h-full rounded-full transition-[width] duration-300 ease-out ${BAR[d.severity] || 'bg-primary'}`} style={{ width: pct(d.confidence) }} />
        </div>
      </div>
      {text.actions.length > 0 && (
        <div><p className="mb-1 font-semibold">{t('doctor.whatToDo')}</p>
          <ul className="list-disc space-y-1 pl-5">{text.actions.map((a) => <li key={a}>{a}</li>)}</ul></div>
      )}
      {d.escalate && <p className="flex items-start gap-2 rounded-xl bg-warn/10 p-3 text-warn"><Send size={16} className="mt-0.5 shrink-0" />{t('doctor.escalate')}</p>}
      {d.alert && <p className="text-bad">{d.alert.message}</p>}
      {d.product_offers?.length > 0 && <ProductOffers offers={d.product_offers} />}
      {d.partner_offer && <p className="flex items-center gap-2 rounded-xl bg-primary-light p-3"><Gift size={16} className="shrink-0 text-brand" />{d.partner_offer.message}</p>}
    </div>
  )
}
