import { useEffect } from 'react'
import { Route, Routes, useLocation } from 'react-router-dom'
import { RequireRole } from './auth'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Register from './pages/Register'
import Farmer from './pages/Farmer'
import District from './pages/District'
import ComingSoon from './pages/ComingSoon'

/** Sahifa almashganda tepaga qaytaradi. */
function ScrollTop() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  return null
}

export default function App() {
  return (
    <>
      <ScrollTop />
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/farmer" element={<RequireRole role="FARMER"><Farmer /></RequireRole>} />
        <Route path="/district" element={<RequireRole role="DISTRICT"><District /></RequireRole>} />
        <Route path="/republic" element={<RequireRole role="REPUBLIC"><ComingSoon title="panel.republic" /></RequireRole>} />
        <Route path="*" element={<Landing />} />
      </Routes>
    </>
  )
}
