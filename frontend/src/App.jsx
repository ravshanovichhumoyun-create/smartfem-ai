import { useEffect } from 'react'
import { Route, Routes, useLocation } from 'react-router-dom'
import { Toaster } from 'sonner'
import { useTheme } from './theme'
import { AnimatePresence, motion } from 'framer-motion'
import { RequireRole } from './auth'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Register from './pages/Register'
import Farmer from './pages/Farmer'
import District from './pages/District'
import Gov from './pages/Gov'
import Shop from './pages/Shop'

/** Sahifa almashganda tepaga qaytaradi. */
function ScrollTop() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  return null
}

export default function App() {
  const location = useLocation()
  const { dark } = useTheme()
  return (
    <>
      <ScrollTop />
      <Toaster position="top-right" richColors closeButton duration={3500} theme={dark ? 'dark' : 'light'} />
      <AnimatePresence mode="wait" initial={false}>
      <motion.div key={location.pathname} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.25, ease: 'easeOut' }}>
      <Routes location={location}>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/farmer" element={<RequireRole role="FARMER"><Farmer /></RequireRole>} />
        <Route path="/district" element={<RequireRole role="DISTRICT"><District /></RequireRole>} />
        <Route path="/republic" element={<RequireRole role="REPUBLIC"><Gov /></RequireRole>} />
        <Route path="/region" element={<RequireRole role="REGION"><Gov /></RequireRole>} />
        <Route path="/shop" element={<RequireRole role="SHOP"><Shop /></RequireRole>} />
        <Route path="*" element={<Landing />} />
      </Routes>
      </motion.div>
      </AnimatePresence>
    </>
  )
}
