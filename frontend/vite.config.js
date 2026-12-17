import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// /api so'rovlari backend'ga (8000-port) yo'naltiriladi, shuning uchun CORS kerak emas
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': process.env.API_TARGET || 'http://127.0.0.1:8000' } },
})
