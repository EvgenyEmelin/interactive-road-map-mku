import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // в dev проксируем на gateway/агрегатор FastAPI
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
})