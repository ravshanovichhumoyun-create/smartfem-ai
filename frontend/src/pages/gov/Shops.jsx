import { MapPin, Package, ShoppingBag, Store, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import { Head, Stats, UnitTable } from './bits'

/** Do'konlar va talab: faqat umumiy raqamlar. Narx, summa va fermer yo'q; talab kamida 2 ta holatda ko'rinadi. */
export default function GovShops() {
  const { t } = useTranslation()
  const { url } = useGov()
  const { data, error } = usePoll(url('/api/gov/shops'))
  return (
    <div className="space-y-6">
      <Head icon={Store} title={t('gov.shops.title')} />
      <ErrorNote text={error} />
      <Stats loading={!data} items={[[t('gov.shops.shops'), data?.shops, Store], [t('gov.shops.products'), data?.products, Package],
        [t('gov.shops.orders'), data?.orders_30d, ShoppingBag], [t('gov.shops.uncovered'), data?.uncovered, TriangleAlert, '', 'bad']]} />
      <div className="card">
        <h2 className="text-lg">{t('gov.shops.demand')}</h2>
        {!data ? <Skeleton className="mt-4 h-32" /> : data.demand.length === 0 ? <Empty icon={ShoppingBag} text={t('gov.shops.noDemand')} /> : (
          <ul className="mt-3 divide-y divide-ink/5 text-sm">
            {data.demand.map((d) => (
              <li key={d.disease} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <span><b>{tr('disease', d.disease)}</b> <span className="text-muted">→ {d.hint}</span></span>
                <span className="flex gap-1.5"><Badge tone="warn">{t('gov.shops.cases', { n: d.cases })}</Badge>
                  <Badge tone={d.products ? 'ok' : 'bad'}>{d.products ? t('gov.shops.inStock', { n: d.products }) : t('gov.shops.noStock')}</Badge></span>
              </li>
            ))}
          </ul>
        )}
      </div>
      <UnitTable title={t('gov.byUnit')} data={data} emptyIcon={MapPin}
        cols={[['shops', t('gov.shops.shops')], ['products', t('gov.shops.products')], ['orders', t('gov.shops.orders')]]} />
    </div>
  )
}
