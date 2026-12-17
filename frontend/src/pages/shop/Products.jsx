import { useState } from 'react'
import { Package, Pencil, Plus, Trash2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { tr } from '../../i18n'
import { money } from '../../format'
import FormModal, { Row } from '../../components/FormModal'
import Reveal from '../../components/Reveal'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'

const KINDS = ['dori', "o'g'it", "urug'"]
const EMPTY = { name: '', kind: 'dori', targets: '', price_uzs: '', discount_percent: 0, stock: 0, unit: 'kg' }

/** Qo'shish/tahrirlash formasi. */
function ProductForm({ product, onClose, onDone }) {
  const { t } = useTranslation()
  const [f, setF] = useState(product ? { ...product } : EMPTY)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault()
    setErr(''); setBusy(true)
    const body = { name: f.name, kind: f.kind, targets: f.targets, unit: f.unit,
      price_uzs: Number(f.price_uzs), discount_percent: Number(f.discount_percent), stock: Number(f.stock) }
    try {
      await (product ? api.patch(`/api/shop/products/${product.id}`, body) : api.post('/api/shop/products', body))
      onDone()
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  return (
    <FormModal title={product ? t('shop.edit') : t('shop.add')} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <Row label={t('shop.name')}><input className="input" value={f.name} onChange={set('name')} autoFocus /></Row>
        <div className="grid grid-cols-2 gap-3">
          <Row label={t('shop.kind')}><select className="input" value={f.kind} onChange={set('kind')}>{KINDS.map((k) => <option key={k} value={k}>{tr('category', k)}</option>)}</select></Row>
          <Row label={t('shop.unit')}><input className="input" value={f.unit} onChange={set('unit')} /></Row>
        </div>
        <Row label={t('shop.targets')}><input className="input" value={f.targets} onChange={set('targets')} placeholder={t('shop.targetsHint')} /></Row>
        <div className="grid grid-cols-3 gap-3">
          <Row label={t('shop.price')}><input className="input" type="number" min={1} value={f.price_uzs} onChange={set('price_uzs')} /></Row>
          <Row label={t('shop.discount')}><input className="input" type="number" min={0} max={90} value={f.discount_percent} onChange={set('discount_percent')} /></Row>
          <Row label={t('shop.stock')}><input className="input" type="number" min={0} value={f.stock} onChange={set('stock')} /></Row>
        </div>
        <ErrorNote text={err} />
        <button className="btn-primary w-full" disabled={busy || f.name.length < 2 || !Number(f.price_uzs)}>{t('common.save')}</button>
      </form>
    </FormModal>
  )
}

/** Mahsulotlarim: ro'yxat, qo'shish, tahrirlash, o'chirish. */
export default function Products() {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll('/api/shop/products')
  const [modal, setModal] = useState(null) // { product? }
  const [err, setErr] = useState('')
  const remove = async (p) => {
    if (!window.confirm(`${t('shop.delete')} ${p.name}`)) return
    setErr('')
    try { await api.del(`/api/shop/products/${p.id}`); reload() } catch (e) { setErr(e.message) }
  }
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg font-bold">{t('shop.myProducts')}</h2>
        <button className="btn-primary" onClick={() => setModal({})}><Plus size={16} />{t('shop.add')}</button>
      </div>
      <ErrorNote text={err || error} />
      {!data ? <Skeleton className="h-40" /> : data.length === 0 ? (
        <div className="card"><Empty icon={Package} text={t('shop.empty')} action={{ label: t('shop.add'), icon: Plus, onClick: () => setModal({}) }} /></div>
      ) : (
        <div className="grid gap-6 sm:grid-cols-2">
          {data.map((p) => (
            <Reveal key={p.id} inView={false} className="card">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0"><p className="font-bold">{p.name}</p>
                  {p.targets && <p className="mt-1 text-xs text-muted">{p.targets.split(',').map((x) => tr('disease', x.trim())).join(', ')}</p>}</div>
                <Badge tone="primary">{tr('category', p.kind)}</Badge>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
                <b>{money(p.price_uzs)}</b>
                {p.discount_percent > 0 && <Badge tone="ok">-{p.discount_percent}%</Badge>}
                <span className={p.stock < 10 ? 'text-warn' : 'text-muted'}>{t('shop.inStock', { n: p.stock, unit: p.unit })}</span>
              </div>
              <div className="mt-4 flex gap-2">
                <button className="btn-ghost" onClick={() => setModal({ product: p })}><Pencil size={16} />{t('shop.edit')}</button>
                <button className="btn-ghost text-bad" onClick={() => remove(p)} aria-label={t('common.delete')}><Trash2 size={16} /></button>
              </div>
            </Reveal>
          ))}
        </div>
      )}
      {modal && <ProductForm product={modal.product} onClose={() => setModal(null)} onDone={() => { setModal(null); reload() }} />}
    </div>
  )
}
