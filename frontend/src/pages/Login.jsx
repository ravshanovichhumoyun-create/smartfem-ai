import { useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { ChevronDown, Send } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { motion } from 'framer-motion'
import AuthShell from '../components/AuthShell'
import Modal from '../components/Modal'
import { ErrorNote } from '../components/ui'
import { api, setAuth, homeFor, getAuth } from '../api'
import { useAuth } from '../auth'

/** Fermer: telefon -> Telegram kodi. */
function FarmerForm({ onDone }) {
  const { t } = useTranslation()
  const [phone, setPhone] = useState('+998')
  const [code, setCode] = useState('')
  const [remember, setRemember] = useState(true)
  const [step, setStep] = useState('phone')
  const [info, setInfo] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const run = (fn) => async (e) => {
    e.preventDefault()
    setError(''); setBusy(true)
    try { await fn() } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  const requestCode = run(async () => {
    const r = await api.post('/api/auth/request-code', { phone }, { auth: false })
    setInfo(r)
    if (r.status === 'code_sent') setStep('code')
  })
  const verify = run(async () => onDone(await api.post('/api/auth/verify-code', { phone, code, remember_me: remember }, { auth: false }), remember))

  if (step === 'code') {
    return (
      <form onSubmit={verify} className="space-y-4">
        <p className="text-sm text-muted">{info.message}</p>
        <div>
          <label className="label" htmlFor="code">{t('auth.code')}</label>
          <input id="code" className="input text-center text-xl tracking-[0.4em]" inputMode="numeric" maxLength={6} autoFocus
            value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} placeholder="••••••" />
        </div>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} /> {t('auth.remember')}</label>
        <ErrorNote text={error} />
        <button className="btn-primary w-full" disabled={busy || code.length !== 6}>{t('auth.login')}</button>
        <button type="button" className="w-full text-sm text-muted" onClick={() => { setStep('phone'); setCode(''); setInfo(null) }}>{t('auth.changePhone')}</button>
      </form>
    )
  }
  return (
    <form onSubmit={requestCode} className="space-y-4">
      <div>
        <label className="label" htmlFor="phone">{t('auth.phone')}</label>
        <input id="phone" className="input" type="tel" autoFocus value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+998 90 123 45 67" />
      </div>
      <ErrorNote text={error} />
      {info?.status === 'need_bot' && (
        <div className="space-y-3 rounded-xl bg-primary-light p-4 text-sm">
          <p>{t('auth.needBot')}</p>
          <a className="btn-primary" href={info.bot_url} target="_blank" rel="noreferrer"><Send size={16} /> {t('auth.openBot')}</a>
        </div>
      )}
      {info?.status === 'not_registered' && (
        <div className="space-y-3 rounded-xl bg-primary-light p-4 text-sm">
          <p>{info.message}</p>
          <Link className="btn-primary" to="/register">{t('auth.register')}</Link>
        </div>
      )}
      <button className="btn-primary w-full" disabled={busy || phone.length < 9}>{t('auth.getCode')}</button>
    </form>
  )
}

/** Davlat xodimi: email + parol. */
const DEMOS = [
  ['republic', 'republic@agro.demo'], ['region1', 'toshkent.viloyat@agro.demo'], ['region2', 'andijon.viloyat@agro.demo'],
  ['district1', 'qibray@agro.demo'], ['district2', 'zangiota@agro.demo'],
]

/** "Demo akkauntlar": har rol uchun tugma, bosilganda email va parol to'ldiriladi. */
function DemoAccounts({ onPick }) {
  const { t } = useTranslation()
  return (
    <details className="group rounded-xl border border-primary/15 bg-primary-light/50 p-3 text-sm dark:bg-primary/10">
      <summary className="flex cursor-pointer list-none items-center justify-between font-semibold">{t('auth.demoAccounts')}<ChevronDown size={16} className="transition group-open:rotate-180" /></summary>
      <div className="mt-3 flex flex-col gap-2">
        {DEMOS.map(([k, email]) => (
          <button type="button" key={k} onClick={() => onPick(email)} className="btn-ghost !justify-between !px-3 !py-2 !text-left !text-xs">
            <span className="font-semibold">{t(`auth.demo.${k}`)}</span><span className="text-muted">{email}</span>
          </button>
        ))}
      </div>
    </details>
  )
}

function StaffForm({ onDone, demo = false }) {
  const { t } = useTranslation()
  const [form, setForm] = useState({ email: '', password: '', remember_me: false })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError(''); setBusy(true)
    try { onDone(await api.post('/api/auth/staff-login', form, { auth: false }), form.remember_me) } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-xs text-muted">{t('auth.staffHint')}</p>
      <div><label className="label" htmlFor="email">{t('auth.email')}</label><input id="email" className="input" type="email" autoFocus value={form.email} onChange={set('email')} /></div>
      <div><label className="label" htmlFor="pw">{t('auth.password')}</label><input id="pw" className="input" type="password" value={form.password} onChange={set('password')} /></div>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.remember_me} onChange={set('remember_me')} /> {t('auth.remember')}</label>
      <ErrorNote text={error} />
      <button className="btn-primary w-full" disabled={busy || !form.email || !form.password}>{t('auth.login')}</button>
      {demo && <DemoAccounts onPick={(email) => setForm({ ...form, email, password: 'Demo2026!' })} />}
    </form>
  )
}

export default function Login() {
  const { t } = useTranslation()
  const [tab, setTab] = useState('farmer')
  const [oneId, setOneId] = useState(false)
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { setAuthState } = useAuth()
  const existing = getAuth()
  if (existing) return <Navigate to={homeFor(existing.role)} replace />

  // Token saqlanadi va rolga qarab tegishli panelga o'tiladi
  const done = (token, remember) => {
    setAuthState(setAuth(token, remember))
    navigate(homeFor(token.role), { replace: true })
  }

  return (
    <AuthShell footer={<>{t('auth.newHere')} <Link to="/register" className="font-semibold text-accent">{t('auth.register')}</Link></>}>
        <div className="card space-y-5 !shadow-2xl !shadow-black/20">
          <h1 className="text-2xl">{t('auth.login')}</h1>
          {params.get('expired') && <p className="rounded-xl bg-warn/15 px-4 py-3 text-sm">{t('auth.expired')}</p>}
          <div className="grid grid-cols-3 gap-1 rounded-xl bg-primary-light p-1 text-sm font-semibold">
            {[['farmer', t('auth.tabFarmer')], ['staff', t('auth.tabStaff')], ['shop', t('auth.tabShop')]].map(([id, label]) => (
              <button key={id} onClick={() => setTab(id)} className={`relative rounded-lg py-2 transition-colors ${tab === id ? 'text-white' : 'text-muted'}`}>
                {tab === id && <motion.span layoutId="login-tab" className="absolute inset-0 rounded-lg bg-gradient-to-br from-primary to-forest shadow-sm" transition={{ type: 'spring', stiffness: 420, damping: 36 }} />}
                <span className="relative">{label}</span>
              </button>
            ))}
          </div>
          {tab === 'farmer' ? <FarmerForm onDone={done} /> : <StaffForm key={tab} onDone={done} demo={tab === 'staff'} />}
          <button className="btn-ghost w-full" onClick={() => setOneId(true)}>{t('auth.oneId')}</button>
        </div>
      {oneId && <Modal title={t('auth.oneId')} onClose={() => setOneId(false)}>{t('auth.oneIdText')}</Modal>}
    </AuthShell>
  )
}
