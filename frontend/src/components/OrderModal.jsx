import { useState } from 'react'
import { toast } from 'sonner'
import { useTranslation } from 'react-i18next'
import { api } from '../api'
import { money } from '../format'
import FormModal, { Row } from './FormModal'
import { ErrorNote } from './ui'

/** Buyurtma oynasi (katalogdan ham, diagnoz taklifidan ham): miqdor tanlanadi, do'kon panelida paydo bo'ladi. */
export default function OrderModal({ farmerId, product, onClose, onDone }) {
  const { t } = useTranslation()
  const [qty, setQty] = useState(1)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const max = product.stock ?? 1000

  const submit = async (e) => {
    e.preventDefault()
    setErr(''); setBusy(true)
    try {
      const o = await api.post(`/api/farmers/${farmerId}/shop/orders`, { product_id: product.id, quantity: Number(qty) }, { quiet: true })
      toast.success(`${t('shop.ordered', { code: o.code })} ${t('shop.showCode')}`)
      onDone?.(o)
      onClose()
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  return (
    <FormModal title={product.name} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <p className="text-sm text-muted">{product.shop_name} · {money(product.final_price_uzs)} / {product.unit}</p>
        <Row label={t('shop.qty')}>
          <input className="input" type="number" min={1} max={max} value={qty} onChange={(e) => setQty(e.target.value)} autoFocus />
        </Row>
        <p className="flex justify-between font-semibold"><span>{t('shop.total')}</span><span>{money(product.final_price_uzs * (Number(qty) || 0))}</span></p>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy || !(Number(qty) >= 1)}>{t('shop.confirm')}</button>
      </form>
    </FormModal>
  )
}
