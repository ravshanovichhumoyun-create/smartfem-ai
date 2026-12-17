import { useState } from 'react'
import { CheckCheck, Eye, Megaphone, ShieldCheck, TriangleAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { tr } from '../../i18n'
import { Badge, Empty, ErrorNote, Skeleton } from '../../components/ui'
import Reveal from '../../components/Reveal'
import { dateTime } from '../../format'

/** Rang: hal qilingan — yashil, yuqori daraja — qizil, qolgani — sariq. */
const tone = (a) => (a.status === 'resolved' ? 'ok' : a.level === 'high' ? 'bad' : 'warn')
const BOX = { ok: 'bg-ok/10', bad: 'bg-bad/10', warn: 'bg-warn/15' }
const TEXT = { ok: 'text-ok', bad: 'text-bad', warn: 'text-warn' }

/** Kasallik ogohlantirishlari: ko'rildi / chora ko'rildi tugmalari va kuzatuvdagi kasalliklar. */
export default function Alerts({ poll, district, onNotify }) {
  const { t } = useTranslation()
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(0)
  const { data, error, reload } = poll

  const mark = async (id, status) => {
    setErr(''); setBusy(id)
    try { await api.patch(`/api/district/alerts/${id}`, { status }); reload() } catch (e) { setErr(e.message) } finally { setBusy(0) }
  }
  const text = (a) => (a.disease
    ? t('district.alertText', { district, count: a.farmers_count || '', disease: tr('disease', a.disease) }) : a.message)

  return (
    <div className="card">
      <h2 className="text-lg">{t('district.alerts')}</h2>
      <div className="mt-4 space-y-3">
        <ErrorNote text={err || error} />
        {!data ? <Skeleton className="h-20" /> : (
          <>
            {data.alerts.length === 0 && data.watch.length === 0 && <Empty icon={ShieldCheck} text={t('district.noAlerts')} />}
            {data.alerts.map((a) => {
              const c = tone(a)
              return (
                <Reveal key={a.id} inView={false} className={`rounded-xl p-4 text-sm ${BOX[c]}`}>
                  <div className="flex items-start gap-3">
                    <TriangleAlert className={`mt-0.5 shrink-0 ${TEXT[c]}`} size={18} />
                    <div className="min-w-0 flex-1">
                      <p>{text(a)}</p>
                      <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                        <Badge tone={c}>{t(`district.status${a.status[0].toUpperCase()}${a.status.slice(1)}`)}</Badge>{dateTime(a.created_at)}
                      </p>
                    </div>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {a.status === 'open' && <button className="btn-ghost !px-3 !py-1.5" disabled={busy === a.id} onClick={() => mark(a.id, 'seen')}><Eye size={14} />{t('district.seen')}</button>}
                    {a.status !== 'resolved' && <button className="btn-primary !px-3 !py-1.5" disabled={busy === a.id} onClick={() => mark(a.id, 'resolved')}><CheckCheck size={14} />{t('district.resolved')}</button>}
                    {a.status !== 'resolved' && <button className="btn-ghost !px-3 !py-1.5" onClick={() => onNotify(text(a))}><Megaphone size={14} />{t('district.notify')}</button>}
                  </div>
                </Reveal>
              )
            })}
            {data.watch.map((w) => (
              <div key={w.disease} className="flex items-center gap-3 rounded-xl bg-ok/10 p-4 text-sm">
                <Eye className="shrink-0 text-ok" size={18} />
                <p className="flex-1">{t('district.watchText', { disease: tr('disease', w.disease), count: w.farmers_count, limit: data.threshold })}</p>
                <Badge tone="ok">{t('district.watch')}</Badge>
              </div>
            ))}
          </>
        )}
      </div>
    </div>
  )
}
