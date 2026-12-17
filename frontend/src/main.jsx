import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { MotionConfig } from 'framer-motion'
import App from './App'
import { AuthProvider } from './auth'
import { ThemeProvider } from './theme'
import './i18n'
import { initRipple } from './ripple'
import './index.css'

initRipple()

// reducedMotion="user": tizimda "harakatni kamaytirish" yoqilgan bo'lsa, animatsiyalar o'chadi
createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <MotionConfig reducedMotion="user" transition={{ duration: 0.28, ease: 'easeOut' }}>
      <BrowserRouter>
        <ThemeProvider>
          <AuthProvider>
            <App />
          </AuthProvider>
        </ThemeProvider>
      </BrowserRouter>
    </MotionConfig>
  </React.StrictMode>,
)
