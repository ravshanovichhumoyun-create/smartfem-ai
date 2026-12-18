// Backend bilan ishlash: token saqlash va so'rovlar. Hamma narsa /api orqali (vite proxy).
import { toast } from 'sonner'
import i18n from './i18n'
const KEY = 'agro_auth'

/** Saqlangan kirish ma'lumoti yoki null (muddati tugagan bo'lsa ham null). */
export function getAuth() {
  try {
    const raw = localStorage.getItem(KEY) || sessionStorage.getItem(KEY)
    const auth = raw ? JSON.parse(raw) : null
    return auth && auth.exp > Date.now() ? auth : null
  } catch {
    return null
  }
}

/** Token javobini saqlaydi. remember bo'lsa brauzer yopilganda ham qoladi. */
export function setAuth(t, remember) {
  clearAuth()
  const auth = { token: t.access_token, role: t.role, farmer_id: t.farmer_id, district_id: t.district_id,
    exp: Date.now() + t.expires_in * 1000 }
  ;(remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify(auth))
  return auth
}

export function clearAuth() {
  localStorage.removeItem(KEY)
  sessionStorage.removeItem(KEY)
}

/** Rolga mos bosh sahifa. */
export const homeFor = (role) => ({ FARMER: '/farmer', DISTRICT: '/district', REGION: '/region', REPUBLIC: '/republic', SHOP: '/shop' })[role] || '/login'

/** Yozish amallari (POST/PATCH/DELETE) natijasi toast bilan ko'rsatiladi. Kirish so'rovlari va jim (quiet) so'rovlar — yo'q. */
async function request(path, opts = {}) {
  const { method = 'GET', auth = true, quiet = false, ok } = opts
  const show = method !== 'GET' && auth && !quiet
  try {
    const res = await rawRequest(path, opts)
    if (show) toast.success(i18n.t(ok || 'toast.saved'))
    return res
  } catch (e) {
    if (show) toast.error(e.message)
    throw e
  }
}

async function rawRequest(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {}
  const a = getAuth()
  if (auth && a) headers.Authorization = `Bearer ${a.token}`
  let payload
  if (body instanceof FormData) payload = body
  else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  let res
  try {
    res = await fetch(path, { method, headers, body: payload })
  } catch {
    throw new Error("Server bilan aloqa yo'q. Birozdan so'ng urinib ko'ring.")
  }
  if (res.status === 401 && auth) {
    // Token muddati tugagan yoki yaroqsiz: kirish sahifasiga qaytaramiz
    clearAuth()
    if (!location.pathname.startsWith('/login')) location.assign('/login?expired=1')
  }
  if (!res.ok) {
    let detail = ''
    try { detail = (await res.json()).detail } catch { /* JSON emas */ }
    throw new Error(typeof detail === 'string' && detail ? detail : `Xatolik (${res.status}). Qaytadan urinib ko'ring.`)
  }
  return res
}

const json = async (path, opts) => (await request(path, opts)).json()

export const api = {
  get: (path) => json(path),
  post: (path, body, opts) => json(path, { method: 'POST', body, ...opts }),
  patch: (path, body, opts) => json(path, { method: 'PATCH', body, ...opts }),
  del: (path, opts) => json(path, { method: 'DELETE', ...opts }),
  /** Faylni (CSV/PDF) token bilan olib, brauzerga yuklab beradi. */
  async download(path, fallbackName) {
    const res = await rawRequest(path)
    const m = /filename="([^"]+)"/.exec(res.headers.get('Content-Disposition') || '')
    const url = URL.createObjectURL(await res.blob())
    const link = Object.assign(document.createElement('a'), { href: url, download: m ? m[1] : fallbackName })
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  },
}

export const BOT_URL = 'https://t.me/agro_platforma_uz_bot'
export const BOT_LOGIN_URL = `${BOT_URL}?start=login`
