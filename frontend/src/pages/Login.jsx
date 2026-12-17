import { useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { Send } from 'lucide-react'
import Logo from '../components/Logo'
import Modal from '../components/Modal'
import Reveal from '../components/Reveal'
import { ErrorNote } from '../components/ui'
import { api, setAuth, homeFor, getAuth } from '../api'
import { useAuth } from '../auth'

/** Fermer: telefon -> Telegram kodi. */
function FarmerForm({ onDone }) {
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
          <label className="label" htmlFor="code">Tasdiqlash kodi</label>
          <input id="code" className="input text-center text-xl tracking-[0.4em]" inputMode="numeric" maxLength={6} autoFocus
            value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} placeholder="••••••" />
        </div>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} /> Meni eslab qol</label>
        <ErrorNote text={error} />
        <button className="btn-primary w-full" disabled={busy || code.length !== 6}>Kirish</button>
        <button type="button" className="w-full text-sm text-muted" onClick={() => { setStep('phone'); setCode(''); setInfo(null) }}>Raqamni o'zgartirish</button>
      </form>
    )
  }
  return (
    <form onSubmit={requestCode} className="space-y-4">
      <div>
        <label className="label" htmlFor="phone">Telefon raqam</label>
        <input id="phone" className="input" type="tel" autoFocus value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+998 90 123 45 67" />
      </div>
      <ErrorNote text={error} />
      {info?.status === 'need_bot' && (
        <div className="space-y-3 rounded-xl bg-primary-light p-4 text-sm">
          <p>Avval botimizga kiring.</p>
          <a className="btn-primary" href={info.bot_url} target="_blank" rel="noreferrer"><Send size={16} /> Botni ochish</a>
        </div>
      )}
      {info?.status === 'not_registered' && (
        <div className="space-y-3 rounded-xl bg-primary-light p-4 text-sm">
          <p>{info.message}</p>
          <Link className="btn-primary" to="/register">Ro'yxatdan o'tish</Link>
        </div>
      )}
      <button className="btn-primary w-full" disabled={busy || phone.length < 9}>Kod olish</button>
    </form>
  )
}

/** Davlat xodimi: email + parol. */
function StaffForm({ onDone }) {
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
      <div><label className="label" htmlFor="email">Email</label><input id="email" className="input" type="email" autoFocus value={form.email} onChange={set('email')} /></div>
      <div><label className="label" htmlFor="pw">Parol</label><input id="pw" className="input" type="password" value={form.password} onChange={set('password')} /></div>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.remember_me} onChange={set('remember_me')} /> Meni eslab qol</label>
      <ErrorNote text={error} />
      <button className="btn-primary w-full" disabled={busy || !form.email || !form.password}>Kirish</button>
    </form>
  )
}

export default function Login() {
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
    <div className="grid min-h-screen place-items-center px-4 py-10">
      <Reveal inView={false} className="w-full max-w-md space-y-6">
        <div className="text-center"><Logo /></div>
        <div className="card space-y-5">
          <h1 className="text-2xl">Kirish</h1>
          {params.get('expired') && <p className="rounded-xl bg-warn/15 px-4 py-3 text-sm">Sessiya tugadi. Qaytadan kiring.</p>}
          <div className="grid grid-cols-2 gap-1 rounded-xl bg-black/5 p-1 text-sm font-semibold">
            {[['farmer', 'Fermer'], ['staff', 'Davlat xodimi']].map(([id, label]) => (
              <button key={id} onClick={() => setTab(id)} className={`rounded-lg py-2 transition ${tab === id ? 'bg-surface shadow-sm' : 'text-muted'}`}>{label}</button>
            ))}
          </div>
          {tab === 'farmer' ? <FarmerForm onDone={done} /> : <StaffForm onDone={done} />}
          <button className="btn-ghost w-full" onClick={() => setOneId(true)}>OneID orqali kirish</button>
        </div>
        <p className="text-center text-sm text-muted">Yangimisiz? <Link to="/register" className="font-semibold text-primary">Ro'yxatdan o'tish</Link></p>
      </Reveal>
      {oneId && <Modal title="OneID orqali kirish" onClose={() => setOneId(false)}>Davlat bilan kelishuvdan keyin ulanadi.</Modal>}
    </div>
  )
}
