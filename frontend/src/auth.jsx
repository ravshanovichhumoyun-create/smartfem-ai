import { createContext, useContext, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { api, clearAuth, getAuth, homeFor } from './api'

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

/** Kirgan foydalanuvchi (/api/auth/me) va chiqish. */
export function AuthProvider({ children }) {
  const [auth, setAuthState] = useState(getAuth())
  const [me, setMe] = useState(null)
  const reloadMe = () => api.get('/api/auth/me').then(setMe).catch(() => {})

  useEffect(() => {
    setMe(null)
    if (auth) api.get('/api/auth/me').then(setMe).catch(() => {})
  }, [auth])

  const logout = () => { clearAuth(); setAuthState(null); location.assign('/login') }
  return <AuthContext.Provider value={{ auth, me, reloadMe, setAuthState, logout }}>{children}</AuthContext.Provider>
}

/** Faqat kerakli rol kira oladi; aks holda /login yoki o'z paneliga. */
export function RequireRole({ role, children }) {
  const { auth } = useAuth()
  if (!auth) return <Navigate to="/login" replace />
  if (auth.role !== role) return <Navigate to={homeFor(auth.role)} replace />
  return children
}
