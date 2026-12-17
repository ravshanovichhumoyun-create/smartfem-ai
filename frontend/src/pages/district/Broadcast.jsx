import { useEffect, useMemo, useState } from 'react'
import { Search, Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import FormModal, { Row } from '../../components/FormModal'
import { ErrorNote } from '../../components/ui'

const AUDIENCES = ['all', 'crop', 'alerted', 'inactive', 'manual']

/** Xabar yuborish oynasi. Kimga: hammasi / ekin / ogohlantirish bor / nofaol / qo'lda tanlash.
 * Yuborishdan oldin "N ta fermerga ketadi" ko'rsatiladi. initial: { audience, crop, disease, farmer_ids, message }. */
export default function Broadcast({ initial = {}, onClose, onDone }) {
  const { t } = useTranslation()
  const [audience, setAudience] = useState(initial.audience || 'all')
  const [crop, setCrop] = useState(initial.crop || '')
  const [disease, setDisease] = useState(initial.disease || '')
  const [ids, setIds] = useState(initial.farmer_ids || [])
  const [message, setMessage] = useState(initial.message || '')
  const [farmers, setFarmers] = useState([])
  const [crops, setCrops] = useState([])
  const [q, setQ] = useState('')
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    api.get('/api/district/farmers').then(setFarmers).catch((e) => setError(e.message))
    api.get('/api/district/crops').then((d) => { setCrops(d.items.map((i) => i.crop)); setCrop((c) => c || d.items[0]?.crop || '') }).catch(() => {})
  }, [])

  const target = useMemo(() => ({
    audience, ...(audience === 'crop' && { crop }), ...(audience === 'alerted' && disease && { disease }),
    ...(audience === 'manual' && { farmer_ids: ids }),
  }), [audience, crop, disease, ids])

  // Auditoriya o'zgarganda nechta fermerga ketishini so'raydi
  useEffect(() => {
    if ((audience === 'manual' && ids.length === 0) || (audience === 'crop' && !crop)) { setPreview({ total: 0, linked: 0, unlinked: 0 }); return undefined }
    let alive = true
    const timer = setTimeout(() => {
      api.post('/api/district/broadcast/preview', target, { quiet: true }).then((p) => alive && (setPreview(p), setError(''))).catch((e) => alive && setError(e.message))
    }, 250)
    return () => { alive = false; clearTimeout(timer) }
  }, [target, audience, ids.length, crop])

  const shown = farmers.filter((f) => `${f.full_name} ${f.farm_name || ''}`.toLowerCase().includes(q.trim().toLowerCase()))
  const toggle = (id) => setIds((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]))

  const send = async (e) => {
    e.preventDefault()
    setError(''); setBusy(true)
    try { setResult(await api.post('/api/district/broadcast', { ...target, message }, { ok: 'toast.sent' })) } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  if (result) {
    return (
      <FormModal title={t('district.broadcastTitle')} onClose={onClose}>
        <div className="space-y-4 text-sm">
          <p className="rounded-xl bg-primary-light p-4">{t('dp.sendResult', { sent: result.sent, linked: result.linked, rest: result.total - result.linked })}</p>
          {result.failed > 0 && <ErrorNote text={t('district.sendFailed', { failed: result.failed })} />}
          <div className="flex gap-3">
            <button className="btn-ghost flex-1" onClick={onClose}>{t('common.close')}</button>
            <button className="btn-primary flex-1" onClick={() => { onClose(); onDone?.() }}>{t('dp.openHistory')}</button>
          </div>
        </div>
      </FormModal>
    )
  }

  return (
    <FormModal title={t('district.broadcastTitle')} onClose={onClose}>
      <form onSubmit={send} className="space-y-4">
        <div>
          <span className="label">{t('dp.toWhom')}</span>
          <div role="radiogroup" className="flex flex-wrap gap-2">
            {AUDIENCES.map((a) => (
              <button type="button" key={a} role="radio" aria-checked={audience === a} onClick={() => { setAudience(a); if (a !== 'alerted') setDisease('') }}
                className={`rounded-full border px-3 py-1.5 text-sm font-semibold transition ${audience === a ? 'border-primary bg-primary-light text-brand' : 'border-ink/10 text-muted hover:text-text'}`}>
                {t(`dp.aud_${a}`)}
              </button>
            ))}
          </div>
        </div>
        {audience === 'crop' && (
          <select className="input" value={crop} onChange={(e) => setCrop(e.target.value)} aria-label={t('dp.crop')}>
            {crops.map((c) => <option key={c} value={c}>{tr('crop', c)}</option>)}
          </select>
        )}
        {audience === 'alerted' && disease && (
          <p className="flex items-center justify-between gap-2 rounded-xl bg-bad/10 px-3 py-2 text-sm text-bad">
            {tr('disease', disease)}<button type="button" className="font-semibold underline" onClick={() => setDisease('')}>{t('dp.allDiseases')}</button>
          </p>
        )}
        {audience === 'manual' && (
          <div className="space-y-2">
            <div className="relative">
              <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
              <input className="input !pl-9" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('district.search')} aria-label={t('district.search')} />
            </div>
            <ul className="max-h-48 divide-y divide-ink/5 overflow-y-auto rounded-xl border border-ink/10 text-sm">
              {shown.map((f) => (
                <li key={f.id}>
                  <label className="flex cursor-pointer items-center gap-3 px-3 py-2 hover:bg-ink/5">
                    <input type="checkbox" className="h-4 w-4 accent-primary" checked={ids.includes(f.id)} onChange={() => toggle(f.id)} />
                    <span className="min-w-0 flex-1 truncate">{f.full_name}<span className="text-muted"> · {f.farm_name}</span></span>
                    {!f.telegram_linked && <span className="text-xs text-warn">{t('dp.noTg')}</span>}
                  </label>
                </li>
              ))}
            </ul>
            <p className="text-xs text-muted">{t('dp.selected', { n: ids.length })}</p>
          </div>
        )}
        <p className={`rounded-xl px-4 py-3 text-sm font-semibold ${preview && preview.linked > 0 ? 'bg-primary-light text-brand' : 'bg-warn/15 text-warn'}`} aria-live="polite">
          {preview ? t('dp.willSend', { n: preview.linked }) : '…'}
          {preview && preview.unlinked > 0 && <span className="block text-xs font-normal">{t('dp.unlinked', { n: preview.unlinked })}</span>}
        </p>
        <Row label={t('district.msgLabel')}>
          <textarea className="input min-h-28" value={message} onChange={(e) => setMessage(e.target.value)} maxLength={1000}
            placeholder={t('district.msgPlaceholder')} required minLength={3} />
        </Row>
        <ErrorNote text={error} />
        <button className="btn-primary w-full" disabled={busy || message.trim().length < 3 || !preview || preview.linked === 0}>
          <Send size={16} />{preview?.linked > 0 ? t('dp.sendTo', { n: preview.linked }) : t('district.send')}
        </button>
      </form>
    </FormModal>
  )
}
