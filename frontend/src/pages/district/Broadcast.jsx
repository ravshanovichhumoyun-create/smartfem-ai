import { useState } from 'react'
import { Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import FormModal, { Row } from '../../components/FormModal'
import { ErrorNote } from '../../components/ui'

/** "Fermerlarga xabar yuborish" oynasi: tumandagi Telegramga ulangan fermerlarga bot orqali. */
export default function Broadcast({ initial = '', onClose }) {
  const { t } = useTranslation()
  const [message, setMessage] = useState(initial)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const send = async (e) => {
    e.preventDefault()
    setError(''); setBusy(true)
    try { setResult(await api.post('/api/district/broadcast', { message })) } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <FormModal title={t('district.broadcastTitle')} onClose={onClose}>
      {result ? (
        <div className="space-y-4 text-sm">
          <p className="rounded-xl bg-primary-light p-4">{t('district.sendResult', { sent: result.sent, linked: result.linked, rest: result.total - result.linked })}</p>
          {result.failed > 0 && <ErrorNote text={t('district.sendFailed', { failed: result.failed })} />}
          <button className="btn-primary w-full" onClick={onClose}>{t('common.close')}</button>
        </div>
      ) : (
        <form onSubmit={send} className="space-y-4">
          <Row label={t('district.msgLabel')}>
            <textarea className="input min-h-32" value={message} onChange={(e) => setMessage(e.target.value)} maxLength={1000}
              placeholder={t('district.msgPlaceholder')} required minLength={3} />
          </Row>
          <p className="text-xs text-muted">{t('district.sendHint')}</p>
          <ErrorNote text={error} />
          <button className="btn-primary w-full" disabled={busy || message.trim().length < 3}><Send size={16} />{t('district.send')}</button>
        </form>
      )}
    </FormModal>
  )
}
