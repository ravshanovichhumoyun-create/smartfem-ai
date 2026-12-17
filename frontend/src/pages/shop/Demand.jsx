import { TrendingUp } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import Reveal from '../../components/Reveal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

/** "Tumanda talab": faqat umumiy raqamlar, fermer ismi/telefoni yo'q. */
export default function Demand() {
  const { t } = useTranslation()
  const { data, error } = usePoll('/api/shop/demand', 15000)
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-bold">{t('shop.demandTitle')}</h2>
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-32" /> : data.items.length === 0 ? (
        <div className="card"><Empty icon={TrendingUp} text={t('shop.demandEmpty')} /></div>
      ) : (
        <div className="grid gap-6 sm:grid-cols-2">
          {data.items.map((x) => (
            <Reveal key={x.disease} inView={false} className="card">
              <p className="text-3xl font-bold text-brand">{x.cases}</p>
              <p className="mt-2 font-semibold">
                {t('shop.demandLine', { district: data.district_name.replace(/ tumani$/, ''), days: data.days, n: x.cases,
                  disease: tr('disease', x.disease), hint: tr('hint', x.hint) })}
              </p>
              <div className="mt-3"><Badge tone={x.products ? 'ok' : 'warn'}>{x.products ? t('shop.demandProducts', { n: x.products }) : t('shop.noProductsMatch')}</Badge></div>
            </Reveal>
          ))}
        </div>
      )}
      <p className="text-xs text-muted">{t('shop.privacy')}</p>
    </div>
  )
}
